"""A4-PDF mit Bildern in einheitlicher Größe, automatisch angeordnet (Logik angelehnt an das tiptoi-Tool)."""
import io
import math
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFont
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


STANDARD_FONTS = {
    "Helvetica": "Helvetica (Sans)", "Helvetica-Bold": "Helvetica fett", "Helvetica-Oblique": "Helvetica kursiv",
    "Times-Roman": "Times (Serif)", "Times-Bold": "Times fett", "Times-Italic": "Times kursiv",
    "Courier": "Courier (Schreibmaschine)", "Courier-Bold": "Courier fett",
}
_font_cache = None


def system_fonts():
    """TrueType-Schriften des PCs (Ubuntu: /usr/share/fonts, ~/.fonts): {Schlüssel: Pfad}."""
    global _font_cache
    if _font_cache is None:
        found = {}
        for root in ("/usr/share/fonts/truetype", str(Path.home() / ".fonts"), str(Path.home() / ".local/share/fonts")):
            for f in sorted(Path(root).rglob("*.ttf")) if Path(root).exists() else []:
                found.setdefault("ttf:" + f.stem, str(f))
        _font_cache = found
    return _font_cache


def list_fonts():
    """[(schlüssel, anzeigename)] – eingebaute Schriften plus Schriften des PCs (mit Umlauten/Unicode)."""
    return list(STANDARD_FONTS.items()) + [(k, k[4:]) for k in system_fonts()]


def resolve_font(key):
    if key in STANDARD_FONTS:
        return key
    path = system_fonts().get(key)
    if not path:
        return "Helvetica-Bold"
    if key not in pdfmetrics.getRegisteredFontNames():
        try:
            pdfmetrics.registerFont(TTFont(key, path))
        except Exception:
            return "Helvetica-Bold"
    return key


@dataclass
class NameStyle:
    font: str = "Helvetica-Bold"
    size_mode: str = "auto"      # auto = passt sich dem Bild an, fixed = feste Größe in pt
    size: float = 14
    color: str = "#1a261f"
    bg: str = "light"            # none | light | dark | custom
    bg_color: str = "#ffffff"
    bg_opacity: float = .82
    vpos: str = "bottom"         # top | middle | bottom | below (unter dem Bild)
    hpos: str = "center"         # left | center | right
    rotation: int = 0            # Schreibrichtung: 0, 90 (aufwärts), 180 (kopfüber), 270 (abwärts)
    upper: bool = False


def _color(hexstr, default="#000000"):
    try:
        return colors.HexColor(hexstr)
    except Exception:
        return colors.HexColor(default)


def _fit(text, font, size, max_len):
    while size > 4 and stringWidth(text, font, size) > max_len:
        size -= 0.5
    return size


def draw_name(c, text, x, y, w, h, st: NameStyle, label_h=0):
    """Name zeichnen. (x, y) = linke untere Ecke des Bildes, w/h Bildgröße."""
    if st.upper:
        text = text.upper()
    font = resolve_font(st.font)
    fg = _color(st.color)
    pad = 2 * mm
    if st.vpos == "below":  # Beschriftungszeile unter dem Bild, immer waagerecht
        L = w - 2 * pad
        size = _fit(text, font, st.size if st.size_mode == "fixed" else label_h * .62, L)
        c.setFillColor(fg); c.setFont(font, size)
        by = y - label_h + (label_h - size * .72) / 2
        {"left": lambda: c.drawString(x + pad, by, text), "right": lambda: c.drawRightString(x + w - pad, by, text)
         }.get(st.hpos, lambda: c.drawCentredString(x + w / 2, by, text))()
        return
    vertical = st.rotation in (90, 270)
    base = (min(h * .28, 14 * mm) if st.size_mode == "auto" else min(st.size * 1.5, (w if vertical else h) * .6))
    bw, bh = (base, h) if vertical else (w, base)
    if vertical:
        bx = {"left": x, "right": x + w - bw}.get(st.hpos, x + (w - bw) / 2); by = y
    else:
        bx = x; by = {"top": y + h - bh, "middle": y + (h - bh) / 2}.get(st.vpos, y)
    if st.bg != "none":
        bgc = {"light": colors.white, "dark": colors.HexColor("#142018")}.get(st.bg) or _color(st.bg_color, "#ffffff")
        c.saveState(); c.setFillColor(bgc, alpha=max(0, min(1, st.bg_opacity))); c.rect(bx, by, bw, bh, stroke=0, fill=1); c.restoreState()
    L, T = (bh, bw) if vertical else (bw, bh)
    size = _fit(text, font, st.size if st.size_mode == "fixed" else T * .62, L - 2 * pad)
    align = "center" if vertical else st.hpos
    if st.rotation == 180:
        align = {"left": "right", "right": "left"}.get(align, align)
    c.saveState()
    c.translate(bx + bw / 2, by + bh / 2); c.rotate(st.rotation)
    c.setFillColor(fg); c.setFont(font, size)
    ty = -size * .35
    {"left": lambda: c.drawString(-L / 2 + pad, ty, text), "right": lambda: c.drawRightString(L / 2 - pad, ty, text)
     }.get(align, lambda: c.drawCentredString(0, ty, text))()
    c.restoreState()


def draw_number(c, number, x, y, w, h, pos):
    """Kleines rundes Nummernschild in einer Ecke des Bildes (x, y = linke untere Ecke)."""
    r = min(w, h) * 0.13
    r = max(r, 3.2 * mm)
    cx = x + r + 1.5 * mm if pos in ("tl", "bl") else x + w - r - 1.5 * mm
    cy = y + h - r - 1.5 * mm if pos in ("tl", "tr") else y + r + 1.5 * mm
    c.saveState()
    c.setFillColorRGB(1, 1, 1); c.setStrokeColorRGB(.15, .2, .17); c.setLineWidth(.6)
    c.circle(cx, cy, r, stroke=1, fill=1)
    text = str(number)
    size = r * (1.0 if len(text) <= 2 else 0.8 if len(text) == 3 else 0.62)
    c.setFillColorRGB(.1, .15, .12); c.setFont("Helvetica-Bold", size)
    c.drawCentredString(cx, cy - size * .35, text)
    c.restoreState()


def draw_cell(c, reader, x, y_top, w, h, person, st, label_h, caption=None, border=True, number=None, num_pos="tl"):
    c.drawImage(reader, x, y_top - h, w, h)
    if border:
        c.setStrokeColorRGB(.6, .6, .6); c.setLineWidth(.3); c.rect(x, y_top - h, w, h)
    if number is not None:
        draw_number(c, number, x, y_top - h, w, h, num_pos if num_pos in ("tl", "tr", "bl", "br") else "tl")
    if person:
        draw_name(c, person, x, y_top - h, w, h, st, label_h)
    elif caption:
        c.setFillColorRGB(0, 0, 0); c.setFont("Helvetica", 8)
        c.drawCentredString(x + w / 2, y_top - h - 4.5 * mm, caption)


def make_pdf(images, width_mm, height_mm, repeat=1, max_total=None, interleave=False, gap_mm=4, margin_mm=10,
             fit="fill", labels=False, border=True, landscape_mode=False, cycle=False, people=None, style=None,
             num_start=None, num_pos="tl"):
    """images: Liste (dateiname, bytes). Gibt (pdf_bytes, anzahl_bilder, anzahl_seiten) zurück."""
    st = style or NameStyle()
    page_w, page_h = landscape(A4) if landscape_mode else A4
    w, h, gap, margin = width_mm * mm, height_mm * mm, gap_mm * mm, margin_mm * mm
    name_below = bool(people) and st.vpos == "below"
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
    gw = cols * w + (cols - 1) * gap
    gh = rows * (h + label_h) + (rows - 1) * gap
    x0, y0 = (page_w - gw) / 2, page_h - (page_h - gh) / 2
    pages = math.ceil(len(seq) / per_page)
    for pos, (idx, person) in enumerate(seq):
        slot = pos % per_page
        if pos and slot == 0:
            c.showPage()
        col, row = slot % cols, slot // cols
        if idx not in readers:
            readers[idx] = prepare(images[idx][1], w, h, fit)
        draw_cell(c, readers[idx], x0 + col * (w + gap), y0 - row * (h + label_h + gap), w, h, person, st, label_h,
                  caption=Path(images[idx][0]).stem[:int(w / 4)] if labels else None, border=border,
                  number=None if num_start is None else num_start + pos, num_pos=num_pos)
    c.save()
    return out.getvalue(), len(seq), pages


def make_preview(image_bytes, width_mm, height_mm, person, style=None, fit="fill", border=True, width_px=640, number=None, num_pos="tl"):
    """Vorschau (PNG) einer einzelnen Zelle, exakt wie im PDF gezeichnet."""
    import pypdfium2 as pdfium
    st = style or NameStyle()
    w, h = width_mm * mm, height_mm * mm
    label_h = 6 * mm if (person and st.vpos == "below") else 0
    if not image_bytes:  # Beispielbild: Farbverlauf
        img = Image.linear_gradient("L").resize((400, 400)).convert("RGB")
        img = ImageOps.colorize(img.convert("L"), "#1f5a3f", "#e57a8a")
        b = io.BytesIO(); img.save(b, "PNG"); image_bytes = b.getvalue()
    out = io.BytesIO()
    c = canvas.Canvas(out, pagesize=(w + 4, h + label_h + 4))
    draw_cell(c, prepare(image_bytes, w, h, fit), 2, h + label_h + 2, w, h, person, st, label_h, border=border, number=number, num_pos=num_pos)
    c.save()
    page = pdfium.PdfDocument(out.getvalue())[0]
    bitmap = page.render(scale=width_px / (w + 4))
    png = io.BytesIO(); bitmap.to_pil().save(png, "PNG")
    return png.getvalue()
