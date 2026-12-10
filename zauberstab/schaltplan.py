#!/usr/bin/env python3
"""Zeichnet den Schaltplan des Zauberstabs. Aufruf: python3 schaltplan.py -> schaltplan.png / schaltplan.svg (braucht matplotlib)"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle

ROT, SCHWARZ, ORANGE, GRUEN, BLAU, LILA = "#d32f2f", "#212121", "#ef6c00", "#2e7d32", "#1565c0", "#7b1fa2"
fig, ax = plt.subplots(figsize=(20, 12.5), dpi=100)
ax.set_xlim(0, 124); ax.set_ylim(-14, 68); ax.set_aspect("equal"); ax.axis("off")
ax.text(62, 65.5, "Schaltplan Zauberstab", ha="center", fontsize=24, fontweight="bold")
ax.text(62, 62, "Jede Linie = ein Kabel. Gleiche Farbe = gleiche Aufgabe. Mehr als diese 10 Kabel ist nicht nötig.", ha="center", fontsize=12, color="#444")

def box(x0, y0, x1, y1, title, color, sub=""):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0.3,rounding_size=1", fc=color, ec="#333", lw=2, alpha=.25))
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0.3,rounding_size=1", fc="none", ec="#333", lw=2))
    ax.text((x0 + x1) / 2, y1 + 3.4, title, ha="center", fontsize=14, fontweight="bold")
    if sub: ax.text((x0 + x1) / 2, y1 + 1.3, sub, ha="center", fontsize=9.5, color="#333")

def pin(x, y, label, side, color="#333"):
    ax.add_patch(Circle((x, y), 0.6, fc="white", ec="#333", lw=1.5, zorder=5))
    if side == "L": ax.text(x + 1.3, y, label, ha="left", va="center", fontsize=11, fontweight="bold", color=color)
    else: ax.text(x - 1.3, y, label, ha="right", va="center", fontsize=11, fontweight="bold", color=color)

def wire(pts, color, lw=3.5):
    xs, ys = zip(*pts); ax.plot(xs, ys, color=color, lw=lw, solid_capstyle="round", zorder=3)

def num(x, y, n):
    ax.add_patch(Circle((x, y), 1.1, fc="#fff8e1", ec="#333", lw=1.5, zorder=6)); ax.text(x, y, str(n), ha="center", va="center", fontsize=11, fontweight="bold", zorder=7)

# --- Akku ---
box(2, 38, 14, 52, "Akku", "#ffe082", "3,7 V LiPo")
pin(14, 47, "+", "R", ROT); pin(14, 41, "−", "R", SCHWARZ)
# --- TP4056 ---
box(26, 34, 46, 54, "TP4056", "#a5d6a7", "Lademodul (lädt über USB-C)")
pin(26, 47, "B+", "L", ROT); pin(26, 41, "B−", "L", SCHWARZ); pin(46, 47, "OUT+", "R", ROT); pin(46, 41, "OUT−", "R", SCHWARZ)
ax.text(36, 37, "USB-C-Buchse\n(zum Laden)", ha="center", fontsize=10, color="#2e7d32")
# --- Schalter ---
box(56, 44, 68, 50, "Schalter", "#d1c4e9", "Mini-Schiebeschalter")
pin(56, 47, "", "L"); pin(68, 47, "", "R")
ax.text(62, 45.2, "EIN / AUS", ha="center", fontsize=9)
# --- ESP32 ---
box(76, 8, 92, 54, "ESP32-C3 SuperMini", "#ef9a9a", "„Gehirn\", sendet per Bluetooth")
pin(76, 47, "5V", "L", ROT); pin(76, 41, "GND", "L", SCHWARZ)
for y, l, c in [(46, "3V3", ORANGE), (40, "GND", SCHWARZ), (34, "GPIO6", GRUEN), (28, "GPIO7", BLAU), (22, "GPIO10", LILA)]:
    pin(92, y, l, "R", c)
ax.text(84, 14, "Antenne für Bluetooth\n(eingebaut)", ha="center", fontsize=10, color="#555")
# --- PN532 ---
box(104, 12, 120, 54, "PN532", "#90caf9", "NFC-Leser (Schalter auf I2C!)")
for y, l, c in [(46, "VCC", ORANGE), (40, "GND", SCHWARZ), (34, "SDA", GRUEN), (28, "SCL", BLAU), (22, "IRQ", LILA)]:
    pin(104, y, l, "L", c)
pin(104, 16, "RSTO", "L", "#888")
ax.text(110, 14, "✗ frei lassen", ha="center", fontsize=10, color="#c62828")
ax.text(112, 19, "Antenne zeigt\nzum Deckel", ha="center", fontsize=9.5, color="#0d47a1")

# --- Kabel: Strom ---
wire([(14, 47), (26, 47)], ROT); num(20, 48.7, 1)
wire([(14, 41), (26, 41)], SCHWARZ); num(20, 42.7, 2)
wire([(46, 47), (56, 47)], ROT); num(51, 48.7, 3)
wire([(68, 47), (76, 47)], ROT); num(72, 48.7, 4)
wire([(46, 41), (76, 41)], SCHWARZ); num(61, 42.7, 5)
# --- Kabel: Leser ---
for y, c, n in [(46, ORANGE, 6), (40, SCHWARZ, 7), (34, GRUEN, 8), (28, BLAU, 9), (22, LILA, 10)]:
    wire([(92, y), (104, y)], c); num(98, y + 1.7, n)

# --- Legende / Anleitung ---
ax.text(2, 31, "Was wird verbunden?", fontsize=15, fontweight="bold")
steps = [
 (ROT, "(1)  Akku + → TP4056 B+", "(4)  Schalter → ESP32 „5V“-Pin"),
 (SCHWARZ, "(2)  Akku − → TP4056 B−", "(5)  TP4056 OUT− → ESP32 GND"),
 (ROT, "(3)  TP4056 OUT+ → Schalter (ein Anschluss)", "(6)  ESP32 3V3 → PN532 VCC"),
 (SCHWARZ, "(7)  ESP32 GND → PN532 GND", "(8)  ESP32 GPIO6 → PN532 SDA"),
 (BLAU, "(9)  ESP32 GPIO7 → PN532 SCL", "(10)  ESP32 GPIO10 → PN532 IRQ"),
]
y = 27.5
for col, a, b in steps:
    ax.plot([2, 4], [y, y], color=col, lw=5); ax.text(5, y, a, fontsize=11.5, va="center"); ax.text(36, y, b, fontsize=11.5, va="center"); y -= 3.4
ax.text(2, 9.5, "Wichtig:", fontsize=13, fontweight="bold", color="#c62828")
tips = ["•  Akku-Pole nicht vertauschen: rot = Plus (+), schwarz = Minus (−). Nur Akkus MIT Schutzschaltung nehmen.",
        "•  PN532: kleine Schalter auf der Platine auf „I2C“ stellen (meist Schalter 1 = ON, 2 = OFF, steht auf der Platine).",
        "•  „RSTO“ am PN532 bleibt unbeschaltet. Der Schalter hat 3 Pins: nur die mittlere und eine äußere werden benutzt.",
        "•  Erst auf dem Tisch testen (Firmware flashen), dann kleben. Beim Löten Akku abgeklemmt lassen."]
for i, t in enumerate(tips): ax.text(2, 6.3 - i * 2.9, t, fontsize=11)
# Farblegende
ax.text(80, 5, "Farben", fontsize=13, fontweight="bold")
for i, (c, t) in enumerate([(ROT, "Plus (Akku-Spannung)"), (SCHWARZ, "Minus / Masse (GND)"), (ORANGE, "3,3 V für den NFC-Leser"), (GRUEN, "Daten (SDA)"), (BLAU, "Takt (SCL)"), (LILA, "Meldung „Sticker da“ (IRQ)")]):
    ax.plot([80, 84], [2 - i * 2.6, 2 - i * 2.6], color=c, lw=5); ax.text(86, 2 - i * 2.6, t, fontsize=11, va="center")
fig.savefig("schaltplan.png", bbox_inches="tight", facecolor="white"); fig.savefig("schaltplan.svg", bbox_inches="tight")
print("schaltplan.png / .svg geschrieben")
