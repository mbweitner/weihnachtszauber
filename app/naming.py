"""Dateinamen der Sprachdateien auswerten (NAME_zettel_X.mp3, begruessung*.mp3, abschluss*.mp3)."""
import re

KIND_RANK = {"begruessung": 0, "zettel": 1, "abschluss": 2, "sonstig": 3}
KIND_TITLE = {"begruessung": "Begrüßung", "zettel": "Zettel", "abschluss": "Abschluss", "sonstig": "Sonstiges"}

_SEP = r"[_\-\s]+"
_PATTERNS = [
    ("zettel", re.compile(rf"^(?P<name>.+?){_SEP}zettel{_SEP}?(?P<num>\d+)(?:{_SEP}.*)?$", re.I)),
    ("zettel", re.compile(rf"^zettel{_SEP}?(?P<num>\d+)(?:{_SEP}(?P<name>.+))?$", re.I)),
    ("begruessung", re.compile(rf"^(?:begruessung|begrüßung|begrussung)(?:{_SEP}(?P<name>.+))?$", re.I)),
    ("abschluss", re.compile(rf"^abschluss(?:{_SEP}(?P<name>.+))?$", re.I)),
    # NAME_begruessung / NAME_abschluss
    ("begruessung", re.compile(rf"^(?P<name>.+?){_SEP}(?:begruessung|begrüßung)$", re.I)),
    ("abschluss", re.compile(rf"^(?P<name>.+?){_SEP}abschluss$", re.I)),
]


def parse_filename(filename: str):
    """Liefert (kind, name, number) aus einem Dateinamen."""
    stem = filename.rsplit(".", 1)[0].strip()
    for kind, rx in _PATTERNS:
        m = rx.match(stem)
        if m:
            d = m.groupdict()
            name = (d.get("name") or "").strip() or None
            if name:
                name = name[0].upper() + name[1:]
            num = int(d["num"]) if d.get("num") else None
            return kind, name, num
    return "sonstig", None, None


def make_label(kind, name, number, filename=""):
    if kind == "zettel":
        base = f"Zettel {number:02d}" if number is not None else "Zettel"
    elif kind in ("begruessung", "abschluss"):
        base = KIND_TITLE[kind]
    else:
        return filename.rsplit(".", 1)[0]
    return f"{name} – {base}" if name else base


def sort_key(row):
    return ((row["name"] or "").lower(), KIND_RANK.get(row["kind"], 9), row["number"] if row["number"] is not None else 0, row["filename"])
