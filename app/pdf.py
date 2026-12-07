"""A4-PDF mit Bildern in einheitlicher Größe, automatisch angeordnet (Logik angelehnt an das tiptoi-Tool)."""
import io
import math
from pathlib import Path

from PIL import Image, ImageOps
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas


def build_sequence(n_images, repeat=1, max_total=None, interleave=False, cycle=False):
    """Indexliste der zu druckenden Bilder. repeat = Wiederholungen je Bild, max_total = Obergrenze insgesamt.
    cycle: Auswahl wiederholt sich so lange, bis max_total erreicht ist."""
    repeat = max(1, repeat)
    if interleave:
        seq = [i for _ in range(repeat) for i in range(n_images)]
    else:
        seq = [i for i in range(n_images) for _ in range(repeat)]
    if cycle and max_total and seq:
        seq = (seq * math.ceil(max_total / len(seq)))
    return seq[:max_total] if max_total else seq


def build_items(n_images, repeat=1, max_total=None, interleave=False, cycle=False, people=None):
    """Liste (bildindex, name|None). people = [(name, anzahl), ...]: je Person so viele Bilder, die Auswahl wird reihum verteilt."""
    if not people:
        return [(i, None) for i in build_sequence(n_images, repeat, max_total, interleave, cycle)]
    items, pos = [], 0
    for name, count in people:
        for _ in range(max(0, count)):
            items.append((pos % n_images, name))
            pos += 1
    return items[:max_total] if max_total else items


def grid(page_w, page_h, margin, gap, w, h, label_h):
    """Spalten/Zeilen, die auf eine Seite passen (alles in Punkt)."""
    cell_h = h + label_h
    cols = int((page_w - 2 * margin + gap) // (w + gap))
    rows = int((page_h - 2 * margin + gap) // (cell_h + gap))
    return max(cols, 0), max(rows, 0)


def prepare(data, w_pt, h_pt, mode):
    """Bild auf Zielgröße bringen: 'fill' = zuschneiden (füllt die Fläche), 'fit' = einpassen (weißer Rand)."""
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    px_w, px_h = int(w_pt / 72 * 250), int(h_pt / 72 * 250)  # ca. 250 dpi
    if mode == "fit":
        img = ImageOps.contain(img, (px_w, px_h))
        bg = Image.new("RGB", (px_w, px_h), "white")
        bg.paste(img, ((px_w - img.width) // 2, (px_h - img.height) // 2))
        img = bg
    else:
        img = ImageOps.fit(img, (px_w, px_h), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=88)
    buf.seek(0)
    return ImageReader(buf)


def _name_on_image(c, name, x, y, w, h, pos):
    """Name als weißes, halbtransparentes Band mit dunkler Schrift unten oder oben auf dem Bild."""
    band = min(h * 0.28, 14 * mm)
    by = y if pos == "bottom" else y + h - band
    c.saveState()
    c.setFillColorRGB(1, 1, 1, alpha=.82)
    c.rect(x, by, w, band, stroke=0, fill=1)
    c.restoreState()
    size = band * 0.62
    while size > 5 and stringWidth(name, "Helvetica-Bold", size) > w * 0.92:
        size -= 0.5
    c.setFillColorRGB(.1, .15, .12)
    c.setFont("Helvetica-Bold", size)
    c.drawCentredString(x + w / 2, by + (band - size * 0.72) / 2, name)


def make_pdf(images, width_mm, height_mm, repeat=1, max_total=None, interleave=False, gap_mm=4, margin_mm=10,
             fit="fill", labels=False, border=True, landscape_mode=False, cycle=False, people=None, name_pos="bottom"):
    """images: Liste (dateiname, bytes). Gibt (pdf_bytes, anzahl_bilder, anzahl_seiten) zurück."""
    page_w, page_h = landscape(A4) if landscape_mode else A4
    w, h, gap, margin = width_mm * mm, height_mm * mm, gap_mm * mm, margin_mm * mm
    name_below = bool(people) and name_pos == "below"
    label_h = 6 * mm if (labels or name_below) else 0
    cols, rows = grid(page_w, page_h, margin, gap, w, h, label_h)
    if not cols or not rows:
        raise ValueError("Bild größer als die Seite (Größe oder Ränder verkleinern).")
    seq = build_items(len(images), repeat, max_total, interleave, cycle, people)
    if not seq:
        raise ValueError("Keine Bilder ausgewählt.")
    readers = {}
    out = io.BytesIO()
    c = canvas.Canvas(out, pagesize=(page_w, page_h))
    c.setTitle("Weihnachtszauber Bilder")
    per_page = cols * rows
    # Raster mittig auf der Seite
    gw = cols * w + (cols - 1) * gap
    gh = rows * (h + label_h) + (rows - 1) * gap
    x0, y0 = (page_w - gw) / 2, page_h - (page_h - gh) / 2
    pages = math.ceil(len(seq) / per_page)
    for pos, (idx, person) in enumerate(seq):
        slot = pos % per_page
        if pos and slot == 0:
            c.showPage()
        col, row = slot % cols, slot // cols
        x = x0 + col * (w + gap)
        y_top = y0 - row * (h + label_h + gap)
        if idx not in readers:
            readers[idx] = prepare(images[idx][1], w, h, fit)
        c.drawImage(readers[idx], x, y_top - h, w, h)
        if border:
            c.setStrokeColorRGB(.6, .6, .6); c.setLineWidth(.3); c.rect(x, y_top - h, w, h)
        if person and not name_below:
            _name_on_image(c, person, x, y_top - h, w, h, name_pos)
        if labels or name_below:
            text = person if name_below else Path(images[idx][0]).stem
            c.setFillColorRGB(0, 0, 0)
            c.setFont("Helvetica-Bold" if name_below else "Helvetica", 9 if name_below else 8)
            c.drawCentredString(x + w / 2, y_top - h - 4.5 * mm, text[:int(w / 4)])
    c.save()
    return out.getvalue(), len(seq), pages
