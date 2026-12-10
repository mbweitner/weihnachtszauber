#!/usr/bin/env python3
"""Zeichnet die Einbauskizze (Draufsicht Stern und Griff, Schnitte) maßstäblich. Maße wie in zauberstab.scad.
Aufruf: python3 einbauskizze.py   ->  einbauskizze.png / einbauskizze.svg   (braucht matplotlib)"""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

# ---- Maße (wie im SCAD) ----
R, RATIO, WALL, GW = 66, 0.54, 2.4, 33
H, BACK, LID, PAD = 16, 2, 2, 7
PN = (42.8, 40.6, 4.0); ESP = (18.2, 24.6, 4.1); BAT = (25.5, 27.5, 8.2); TP = (17.2, 28.2, 4.3)
SW = (3.9, 8.6, 3.7); C_BOARD, C_LEN, GAP, EXTRA, ENDW, TOP = 0.8, 0.6, 4, 30, 3.2, 2
IW = GW - 2 * WALL
R_IN = R * RATIO
tipx, tipy = R * math.cos(math.radians(-54)), R * math.sin(math.radians(-54))
NECK = -R_IN - (GW / 2) * abs((-R_IN - tipy) / (0 - tipx)) - 0.5
STAR = [((R if i % 2 == 0 else R_IN) * math.cos(math.radians(90 + i * 36)),
         (R if i % 2 == 0 else R_IN) * math.sin(math.radians(90 + i * 36))) for i in range(10)]
esp_y, bat_y, tp_y = ESP[0] + 2 * C_LEN, BAT[1] + 2 * C_LEN, TP[1] + 2 * C_LEN
d_esp = EXTRA; d_bat = d_esp + esp_y + GAP; d_tp = d_bat + bat_y + GAP
INNER_L = d_tp + tp_y; TOTAL_L = TOP + INNER_L + ENDW

fig = plt.figure(figsize=(16, 11), dpi=110)
fig.suptitle("Zauberstab – Einbauskizze (Maße in mm, maßstäblich)", fontsize=16, fontweight="bold")

def dim(ax, p1, p2, text, off=0, horiz=True, color="k"):
    (x1, y1), (x2, y2) = p1, p2
    if horiz:
        y = y1 + off
        ax.annotate("", (x1, y), (x2, y), arrowprops=dict(arrowstyle="<->", color=color, lw=0.8))
        ax.text((x1 + x2) / 2, y + (1.0 if off >= 0 else -3), text, ha="center", fontsize=8.5, color=color)
    else:
        x = x1 + off
        ax.annotate("", (x, y1), (x, y2), arrowprops=dict(arrowstyle="<->", color=color, lw=0.8))
        ax.text(x + (1 if off >= 0 else -1), (y1 + y2) / 2, text, ha="left" if off >= 0 else "right", va="center", fontsize=8.5, color=color, rotation=90)

# ---- 1: Stern von vorn (Deckel abgenommen) ----
ax = fig.add_axes([0.03, 0.40, 0.46, 0.52]); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("① Stern von vorn (Deckel ab): PN532 in der Mitte", fontsize=11)
ax.add_patch(Polygon(STAR, closed=True, fc="#dfeee5", ec="#2e7d4f", lw=2))
ax.add_patch(Rectangle((-GW / 2, NECK), GW, -NECK - R_IN + 8, fc="#dfeee5", ec="#2e7d4f", lw=2))
ax.add_patch(Rectangle((-PN[0] / 2, -PN[1] / 2), PN[0], PN[1], fc="#90caf9", ec="#1565c0", lw=1.5, alpha=.9))
pw, ph = PN[0] + 2 * C_BOARD, PN[1] + 2 * C_BOARD
for sx in (-1, 1):
    for sy in (-1, 1):
        ax.add_patch(Rectangle((sx * pw / 2 - (7 if sx > 0 else 0), sy * ph / 2 - (7 if sy > 0 else 0)), 7, 7, fc="#ffe0b2", ec="#ef6c00", lw=.8))
        ax.add_patch(Rectangle((sx * pw / 2 - (0 if sx > 0 else 2.5), sy * ph / 2 - (0 if sy > 0 else 2.5)), 2.5, 2.5, fc="#ef6c00", ec="#ef6c00"))
ax.add_patch(Rectangle((-10, NECK), 20, 12, fc="none", ec="#8b5a2b", lw=2, ls="--"))
ax.text(0, 0, "PN532\n42,8 × 40,6 × 4\nAntennenseite zum Deckel", ha="center", va="center", fontsize=10, color="#0d47a1")
ax.text(0, NECK + 5, "Zapfen\n(Griff)", ha="center", fontsize=8, color="#8b5a2b")
ax.text(-60, 55, "orange: 4 Auflagen (7 mm hoch)\nbraun gestrichelt: Griffzapfen", fontsize=8, color="#ef6c00")
dim(ax, (-PN[0] / 2, -ph / 2 - 6), (PN[0] / 2, -ph / 2 - 6), "42,8 (+1,6 Luft)", 0)
ax.set_xlim(-70, 70); ax.set_ylim(NECK - 12, R + 8)

# ---- 2: Griff von vorn ----
ax = fig.add_axes([0.52, 0.04, 0.46, 0.88]); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("② Griff von vorn (Deckel ab), Länge oben → unten", fontsize=11)
ax.add_patch(Rectangle((-GW / 2, -TOTAL_L), GW, TOTAL_L, fc="#efe3d3", ec="#8b5a2b", lw=2))
ax.add_patch(Rectangle((-IW / 2, -(TOTAL_L - ENDW)), IW, TOTAL_L - ENDW - TOP, fc="white", ec="#8b5a2b", lw=1))
ax.add_patch(Rectangle((-10, 0), 20, 12, fc="#efe3d3", ec="#8b5a2b", lw=1.5, ls="--"))
def part(x0, d0, w, l, color, label, ec):
    ax.add_patch(Rectangle((x0, -(TOP + d0) - l), w, l, fc=color, ec=ec, lw=1.5))
    ax.text(x0 + w / 2, -(TOP + d0) - l / 2, label, ha="center", va="center", fontsize=9)
part(IW / 2 - ESP[1], d_esp + C_LEN, ESP[1], ESP[0], "#ef9a9a", "ESP32-C3\n24,6 × 18,2 × 4,1\nUSB-C → rechts\n(Fenster Seitenwand)", "#c62828")
part(-BAT[0] / 2, d_bat + C_LEN, BAT[0], BAT[1], "#ffe082", "Akku\n25,5 × 27,5 × 8,2", "#f9a825")
part(-IW / 2 + C_BOARD, d_tp + C_LEN, TP[0], TP[1], "#a5d6a7", "TP4056\n17,2 × 28,2 × 4,3\nUSB-C → unten", "#2e7d32")
swx = IW / 2 - (IW - TP[0] - 2 * C_BOARD) / 2
ax.add_patch(Rectangle((swx - SW[1] / 2, -TOTAL_L + ENDW), SW[1], SW[2], fc="#b39ddb", ec="#4527a0", lw=1.5))
ax.text(swx + 1, -TOTAL_L + ENDW + 6, "Schalter\nHebel durch\nEndwand", ha="center", fontsize=7, color="#4527a0")
ax.text(0, -(TOP + 12), "Leerstrecke\n(Kabel, Griff)", ha="center", fontsize=8, color="#555")
ax.text(-GW / 2 - 2, -TOTAL_L / 2, "Wandstärke 2,4  ·  Innenbreite 28,2", rotation=90, ha="right", va="center", fontsize=8)
dim(ax, (-GW / 2, 4), (GW / 2, 4), "33 außen", 0)
dim(ax, (GW / 2, 0), (GW / 2, -TOTAL_L), f"{TOTAL_L:.0f} lang", 6, horiz=False)
ax.set_xlim(-30, 34); ax.set_ylim(-TOTAL_L - 8, 22)

# ---- 3: Schnitt Stern ----
ax = fig.add_axes([0.04, 0.22, 0.44, 0.15]); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("③ Schnitt durch den Stern (Mitte, Seitenansicht)", fontsize=11)
W3 = 60
ax.add_patch(Rectangle((-W3, 0), 2 * W3, BACK, fc="#2e7d4f", ec="k"))
ax.add_patch(Rectangle((-W3, H - LID), 2 * W3, LID, fc="#f2c14e", ec="k"))
ax.add_patch(Rectangle((-W3, BACK), WALL, H - BACK - LID, fc="#2e7d4f", ec="k")); ax.add_patch(Rectangle((W3 - WALL, BACK), WALL, H - BACK - LID, fc="#2e7d4f", ec="k"))
for sx in (-1, 1):
    ax.add_patch(Rectangle((sx * 21.4 - (3.5 if sx > 0 else -3.5) if False else (sx * 21.4 - 3.5), BACK), 7, PAD, fc="#ffe0b2", ec="#ef6c00"))
ax.add_patch(Rectangle((-PN[0] / 2, BACK + PAD), PN[0], PN[2], fc="#90caf9", ec="#1565c0"))
ax.text(0, BACK + PAD + PN[2] / 2, "PN532 (4 mm)", ha="center", va="center", fontsize=8)
ax.text(-40, H - LID / 2, "Deckel 2 mm", ha="center", va="center", fontsize=8)
ax.text(0, BACK / 2, "Boden 2 mm", ha="center", va="center", fontsize=8, color="w")
ax.text(0, BACK + 3, "Auflagen 7 mm", ha="center", fontsize=8, color="#ef6c00")
ax.annotate("1 mm Luft", (30, H - LID), (38, BACK + 3), fontsize=8, arrowprops=dict(arrowstyle="->"))
ax.set_xlim(-W3 - 5, W3 + 5); ax.set_ylim(-2, H + 3)

# ---- 4: Schnitt Griff ----
ax = fig.add_axes([0.04, 0.04, 0.44, 0.15]); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("④ Schnitt durch den Griff (quer, auf Höhe des Akkus)", fontsize=11)
ax.add_patch(Rectangle((-GW / 2, 0), GW, BACK, fc="#8b5a2b", ec="k")); ax.add_patch(Rectangle((-GW / 2, H - LID), GW, LID, fc="#f2c14e", ec="k"))
ax.add_patch(Rectangle((-GW / 2, BACK), WALL, H - BACK - LID, fc="#8b5a2b", ec="k")); ax.add_patch(Rectangle((GW / 2 - WALL, BACK), WALL, H - BACK - LID, fc="#8b5a2b", ec="k"))
ax.add_patch(Rectangle((-BAT[0] / 2, BACK), BAT[0], BAT[2], fc="#ffe082", ec="#f9a825"))
ax.text(0, BACK + BAT[2] / 2, "Akku 25,5 × 8,2", ha="center", va="center", fontsize=9)
ax.text(0, H - LID - 1.2, f"Innenhöhe {H - BACK - LID} mm, Innenbreite {IW:.1f} mm", ha="center", fontsize=8)
ax.set_xlim(-GW / 2 - 4, GW / 2 + 4); ax.set_ylim(-2, H + 3)

fig.text(0.03, 0.005, "Alles wird mit Heißkleber/Doppelklebeband festgeklebt. Deckel stecken ein (Steckrand), dazu je ein Tropfen Sekundenkleber. Griffzapfen in den Sternkragen kleben.", fontsize=9)
fig.savefig("einbauskizze.png"); fig.savefig("einbauskizze.svg")
print("einbauskizze.png / .svg geschrieben")
