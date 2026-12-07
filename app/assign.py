"""Zuordnungslogik (aus dem tiptoi-Tool übernommen): reihe, einmalig, verteilt, frei."""
import random

from .naming import sort_key

MODES = {
    "reihe": "Reihe – der Reihe nach, nächster noch nicht vergebener Sound",
    "einmalig": "Einmalig – zufällig, jeder Sound nur einmal",
    "verteilt": "Verteilt – zufällig, aber möglichst gleichmäßig (seltenste zuerst)",
    "frei": "Frei – rein zufällig, Wiederholungen erlaubt",
}


def pick_sound(c, mode, name=None, kind=None):
    """Wählt einen Sound. Gibt Zeile oder None zurück (Pool leer/aufgebraucht)."""
    q, args = "SELECT s.*, (SELECT COUNT(*) FROM tags t WHERE t.sound_id=s.id) AS used FROM sounds s WHERE 1=1", []
    if name:
        q += " AND s.name = ? COLLATE NOCASE"; args.append(name)
    if kind:
        q += " AND s.kind = ?"; args.append(kind)
    rows = sorted(c.execute(q, args).fetchall(), key=sort_key)
    if not rows:
        return None
    if mode == "reihe":
        free = [r for r in rows if r["used"] == 0]
        return free[0] if free else None
    if mode == "einmalig":
        free = [r for r in rows if r["used"] == 0]
        return random.choice(free) if free else None
    if mode == "verteilt":
        low = min(r["used"] for r in rows)
        return random.choice([r for r in rows if r["used"] == low])
    return random.choice(rows)
