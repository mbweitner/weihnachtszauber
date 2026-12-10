#!/usr/bin/env python3
"""Einbauskizze V3 (schlank): Stern mit Hals (PN532, ESP32, Akku) und dünner Griff (TP4056, Schalter). Maße wie in zauberstab_v3.scad."""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Rectangle, Circle
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

R, RATIO, GW, HW, RT, RV, WALL, HWALL = 70, .54, 33, 22.4, 3.5, 3, 2.4, 2.0
H, HH, BACK, LID, PAD = 16, 10, 2, 2, 7
PN = (40.6, 42.8); PCB = 1.6
H1, H2 = (-12.2, -14.2), (13.4, 14.2)
HOLE, PEG, BARB = 3.0, 2.75, 3.7
ESP = (18.2, 24.6, 4.1); BAT = (25.5, 27.5, 8.2); TP = (17.2, 28.2, 4.3)
CB, CL, GAP, TAPER, ENDW, TOP, EXTRA_H = .5, .4, 4, 14, 3.2, 2, 70
IW, HIW = GW - 2 * WALL, HW - 2 * HWALL
RIN = R * RATIO
esp_y, bat_y, tp_len = ESP[0] + 2 * CL, BAT[1] + 2 * CL, TP[1] + 2 * CL
Y_E0 = -(PN[1] / 2 + CB + 3.5); Y_B0 = Y_E0 - esp_y - GAP
Y_WIN = Y_B0 - bat_y - 2; Y_W = Y_WIN - WALL; Y_T = Y_W - TAPER
pts = [((R if i % 2 == 0 else RIN) * math.cos(math.radians(90 + i * 36)), (R if i % 2 == 0 else RIN) * math.sin(math.radians(90 + i * 36))) for i in range(10)]
raw = unary_union([Polygon(pts), box(-GW / 2, Y_W, GW / 2, -RIN + 8), Polygon([(-GW / 2, Y_W + .01), (GW / 2, Y_W + .01), (HW / 2, Y_T), (-HW / 2, Y_T)])])
out = raw.buffer(-RT, join_style=2).buffer(RT).buffer(RV, join_style=2).buffer(-RV)
H_TOTAL = TOP + EXTRA_H + tp_len + ENDW

fig = plt.figure(figsize=(18, 12), dpi=100)
fig.suptitle("Zauberstab V3 (schlank) – Einbauskizze, Maße in mm, maßstäblich", fontsize=17, fontweight="bold")

ax = fig.add_axes([0.01, 0.13, 0.55, 0.80]); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("① Stern mit Hals von vorn (Deckel ab) – hier sitzen PN532, ESP32-C3 und Akku", fontsize=12)
ax.add_patch(MPoly(list(out.exterior.coords), fc="#dfeee5", ec="#2e7d4f", lw=2))
ax.add_patch(Rectangle((-PN[0] / 2, -PN[1] / 2), PN[0], PN[1], fc="#e53935", ec="#8e0000", alpha=.85))
ax.add_patch(Rectangle((-PN[0] / 2 + 6, -PN[1] / 2 + 6), PN[0] - 12, PN[1] - 12, fc="#90caf9", ec="none", alpha=.6))
for h in (H1, H2):
    ax.add_patch(Circle(h, HOLE / 2, fc="white", ec="k")); ax.add_patch(Circle(h, PEG / 2, fc="#ef6c00", ec="#ef6c00"))
ax.text(0, 3, "PN532 40,6 × 42,8\nChip-Seite zum Deckel\n2 Rastzapfen (orange)", ha="center", va="center", fontsize=10, color="#0d47a1")
ax.text(0, -PN[1] / 2 - 2.3, "↓ Lötpads zum Hals", ha="center", fontsize=9, color="#c62828")
ax.add_patch(Rectangle((IW / 2 - ESP[1], Y_E0 - esp_y / 2 - ESP[0] / 2), ESP[1], ESP[0], fc="#ef9a9a", ec="#c62828", lw=1.5))
ax.text(IW / 2 - ESP[1] / 2, Y_E0 - esp_y / 2, "ESP32-C3\nUSB-C → Fenster rechts", ha="center", va="center", fontsize=9)
ax.add_patch(Rectangle((-BAT[0] / 2, Y_B0 - CL - BAT[1]), BAT[0], BAT[1], fc="#ffe082", ec="#f9a825", lw=1.5))
ax.text(0, Y_B0 - CL - BAT[1] / 2, "Akku 25,5 × 27,5 × 8,2", ha="center", va="center", fontsize=10)
ax.add_patch(Rectangle((-HW / 2, Y_T), HW, 0.1, fc="#8b5a2b", ec="#8b5a2b", lw=3))
ax.text(40, Y_T + 4, "← hier steckt der Griff\n(Zapfen, verklebt)", fontsize=10, color="#8b5a2b")
ax.annotate("Wandstärke 2,4", (GW / 2, Y_B0 - 10), (28, Y_B0 - 22), fontsize=9, arrowprops=dict(arrowstyle="->"))
ax.set_xlim(-72, 72); ax.set_ylim(Y_T - 6, R + 6)

ax = fig.add_axes([0.58, 0.13, 0.40, 0.80]); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("② Schlanker Griff (nur 22,4 × 10), Deckel ab", fontsize=12)
ax.add_patch(Rectangle((-HW / 2, -H_TOTAL), HW, H_TOTAL, fc="#efe3d3", ec="#8b5a2b", lw=2))
ax.add_patch(Rectangle((-HIW / 2, -(H_TOTAL - ENDW)), HIW, H_TOTAL - ENDW - TOP, fc="white", ec="#8b5a2b"))
ax.add_patch(Rectangle((-HIW / 2 + .2, -(TOP + EXTRA_H + CL) - TP[1]), TP[0], TP[1], fc="#a5d6a7", ec="#2e7d32", lw=1.5))
ax.text(-HIW / 2 + .2 + TP[0] / 2, -(TOP + EXTRA_H + CL) - TP[1] / 2, "TP4056\n17,2 × 28,2\nUSB-C → unten", ha="center", va="center", fontsize=9)
ax.add_patch(Rectangle((HIW / 2 - 3.7, -(TOP + 24) - 4.3), 3.7, 8.6, fc="#b39ddb", ec="#4527a0"))
ax.annotate("Schalter, Hebel\ndurch die Seitenwand", (HIW / 2, -(TOP + 24)), (-35, -(TOP + 24) + 6), fontsize=9, color="#4527a0", arrowprops=dict(arrowstyle="->", color="#4527a0"))
ax.text(0, -(TOP + 12 + 5), "Kabel (4 Stück) laufen\ndurch den Zapfen nach oben", ha="center", fontsize=9, color="#555")
ax.annotate("", (HW / 2 + 5, 0), (HW / 2 + 5, -H_TOTAL), arrowprops=dict(arrowstyle="<->")); ax.text(HW / 2 + 7, -H_TOTAL / 2, f"{H_TOTAL:.0f} lang", rotation=90, va="center", fontsize=9)
ax.set_xlim(-45, 22); ax.set_ylim(-H_TOTAL - 6, 14)

ax = fig.add_axes([0.04, 0.02, 0.22, 0.10]); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("③ Schnitt Hals (Akku)", fontsize=11)
ax.add_patch(Rectangle((-GW / 2, 0), GW, BACK, fc="#2e7d4f", ec="k")); ax.add_patch(Rectangle((-GW / 2, H - LID), GW, LID, fc="#f2c14e", ec="k"))
ax.add_patch(Rectangle((-GW / 2, BACK), WALL, H - BACK - LID, fc="#2e7d4f", ec="k")); ax.add_patch(Rectangle((GW / 2 - WALL, BACK), WALL, H - BACK - LID, fc="#2e7d4f", ec="k"))
ax.add_patch(Rectangle((-BAT[0] / 2, BACK), BAT[0], BAT[2], fc="#ffe082", ec="#f9a825")); ax.text(0, BACK + BAT[2] / 2, "Akku", ha="center", va="center", fontsize=8)
ax.set_xlim(-GW / 2 - 2, GW / 2 + 2); ax.set_ylim(-1, H + 1)

ax = fig.add_axes([0.30, 0.02, 0.18, 0.10]); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("④ Schnitt Griff (TP4056)", fontsize=11)
ax.add_patch(Rectangle((-HW / 2, 0), HW, BACK, fc="#8b5a2b", ec="k")); ax.add_patch(Rectangle((-HW / 2, HH - LID), HW, LID, fc="#f2c14e", ec="k"))
ax.add_patch(Rectangle((-HW / 2, BACK), HWALL, HH - BACK - LID, fc="#8b5a2b", ec="k")); ax.add_patch(Rectangle((HW / 2 - HWALL, BACK), HWALL, HH - BACK - LID, fc="#8b5a2b", ec="k"))
ax.add_patch(Rectangle((-TP[0] / 2, BACK), TP[0], TP[2], fc="#a5d6a7", ec="#2e7d32")); ax.text(0, BACK + TP[2] / 2, "TP4056", ha="center", va="center", fontsize=7)
ax.set_xlim(-HW / 2 - 2, HW / 2 + 2); ax.set_ylim(-1, HH + 1)

fig.text(.50, .06, "Reihenfolge im Stern von oben: PN532, ESP32-C3, Akku. Der Akku liegt ca. 26 mm von der PN532-Platine entfernt,\nsein Metall sollte das Lesen kaum stören (bitte am fertigen Stab testen). Beide Deckel und den Griffzapfen verkleben (Kleinkind!).", fontsize=10)
fig.savefig("einbauskizze_v3.png"); fig.savefig("einbauskizze_v3.svg"); print("ok")
