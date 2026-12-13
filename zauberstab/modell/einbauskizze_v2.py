#!/usr/bin/env python3
"""Einbauskizze V2: PN532 mit Rastzapfen, Griff, Schnitt durch einen Zapfen. Maße wie in zauberstab_v2.scad. Braucht matplotlib, shapely."""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Rectangle, Circle
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

R, RATIO, GW, RT, RV, WALL = 70, .54, 33, 3.5, 3, 2.4
H, BACK, LID, PAD = 16, 2, 2, 7
PN = (40.6, 42.8); PCB = 1.6; PNH = 4.0
H1, H2 = (-12.2, -14.2), (13.4, 14.2)
HOLE, PEG, BARB = 3.0, 2.5, 3.5
ESP = (18.2, 24.6, 4.1); BAT = (25.5, 27.5, 8.2); TP = (17.2, 28.2, 4.3)
CB, CL, GAP, EXTRA, ENDW, TOP = .5, .4, 4, 70, 3.2, 2
ESP_D = 28   # Abstand des ESP32-Fachs vom oberen Griffende
IW = GW - 2 * WALL; RIN = R * RATIO
tx, ty = R * math.cos(math.radians(-54)), R * math.sin(math.radians(-54))
NECK = -RIN - (GW / 2) * abs((-RIN - ty) / (0 - tx)) - .5
pts = [((R if i % 2 == 0 else RIN) * math.cos(math.radians(90 + i * 36)), (R if i % 2 == 0 else RIN) * math.sin(math.radians(90 + i * 36))) for i in range(10)]
raw = unary_union([Polygon(pts), box(-GW / 2, NECK, GW / 2, NECK + (-NECK - RIN + 8))])
out = raw.buffer(-RT, join_style=2).buffer(RT).buffer(RV, join_style=2).buffer(-RV)
esp_y, bat_y, tp_y = ESP[0] + 2 * CL, BAT[1] + 2 * CL, TP[1] + 2 * CL
d_esp = ESP_D; d_bat = EXTRA + esp_y + GAP; d_tp = d_bat + bat_y + GAP
TOTAL = TOP + d_tp + tp_y + ENDW

fig = plt.figure(figsize=(18, 11), dpi=100)
fig.suptitle("Zauberstab V2 – Einbauskizze (Maße in mm, maßstäblich)", fontsize=17, fontweight="bold")

ax = fig.add_axes([0.02, 0.30, 0.50, 0.60]); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("① Stern von vorn (Deckel ab): PN532 auf zwei Rastzapfen", fontsize=12)
ax.add_patch(MPoly(list(out.exterior.coords), fc="#dfeee5", ec="#2e7d4f", lw=2))
ax.add_patch(Rectangle((-PN[0] / 2, -PN[1] / 2), PN[0], PN[1], fc="#e53935", ec="#8e0000", lw=1.5, alpha=.85))
ax.add_patch(Rectangle((-PN[0] / 2 + 6, -PN[1] / 2 + 6), PN[0] - 12, PN[1] - 12, fc="#90caf9", ec="none", alpha=.6))
for h in (H1, H2):
    ax.add_patch(Circle(h, HOLE / 2, fc="white", ec="k")); ax.add_patch(Circle(h, PEG / 2, fc="#ef6c00", ec="#ef6c00"))
    ax.add_patch(Circle(h, 3.2, fc="none", ec="#ef6c00", lw=1.5, ls="--"))
ax.annotate("Rastzapfen (orange)\nin den Löchern der Platine", H2, (30, 38), fontsize=10, color="#ef6c00", arrowprops=dict(arrowstyle="->", color="#ef6c00"))
ax.annotate("zweiter Zapfen", H1, (-52, -30), fontsize=10, color="#ef6c00", arrowprops=dict(arrowstyle="->", color="#ef6c00"))
ax.text(0, 3, "PN532 40,6 × 42,8\nChip-Seite zum Deckel", ha="center", fontsize=10, color="#0d47a1", va="center")
ax.text(0, -PN[1] / 2 - 3, "↓ Lötpads (SCL SDA VCC GND) zum Griff", ha="center", fontsize=9, color="#c62828")
ax.add_patch(Rectangle((-10, NECK), 20, 12, fc="none", ec="#8b5a2b", lw=2, ls="--"))
ax.text(0, NECK + 5, "Zapfen\n(Griff)", ha="center", fontsize=8, color="#8b5a2b")
ax.set_xlim(-72, 72); ax.set_ylim(-60, R + 8)

ax = fig.add_axes([0.56, 0.03, 0.42, 0.87]); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("② Griff von vorn (Deckel ab)", fontsize=12)
ax.add_patch(Rectangle((-GW / 2, -TOTAL), GW, TOTAL, fc="#efe3d3", ec="#8b5a2b", lw=2))
ax.add_patch(Rectangle((-IW / 2, -(TOTAL - ENDW)), IW, TOTAL - ENDW - TOP, fc="white", ec="#8b5a2b"))
def part(x0, d0, w, l, c, t, e):
    ax.add_patch(Rectangle((x0, -(TOP + d0) - l), w, l, fc=c, ec=e, lw=1.5)); ax.text(x0 + w / 2, -(TOP + d0) - l / 2, t, ha="center", va="center", fontsize=9)
part(IW / 2 - ESP[1], d_esp + CL, ESP[1], ESP[0], "#ef9a9a", "ESP32-C3\nUSB-C → rechts (Fenster)", "#c62828")
part(-BAT[0] / 2, d_bat + CL, BAT[0], BAT[1], "#ffe082", "Akku\n25,5 × 27,5 × 8,2", "#f9a825")
part(-IW / 2 + CB, d_tp + CL, TP[0], TP[1], "#a5d6a7", "TP4056\nUSB-C → unten", "#2e7d32")
swx = IW / 2 - (IW - TP[0] - 2 * CB) / 2
ax.add_patch(Rectangle((swx - 4.3, -TOTAL + ENDW), 8.6, 3.7, fc="#b39ddb", ec="#4527a0")); ax.text(swx + 1, -TOTAL + ENDW + 6, "Schalter", ha="center", fontsize=8, color="#4527a0")
ax.text(0, -(TOP + (ESP_D + esp_y + EXTRA + esp_y + GAP) / 2), f"Platz für Kabel\n({EXTRA + GAP - ESP_D:.0f} mm zwischen\nESP32 und Akku)", ha="center", va="center", fontsize=10, color="#555")
ax.annotate("", (GW / 2 + 5, 0), (GW / 2 + 5, -TOTAL), arrowprops=dict(arrowstyle="<->")); ax.text(GW / 2 + 7, -TOTAL / 2, f"{TOTAL:.0f} lang", rotation=90, va="center", fontsize=9)
ax.set_xlim(-26, 30); ax.set_ylim(-TOTAL - 6, 16)

ax = fig.add_axes([0.03, 0.04, 0.50, 0.22]); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("③ Schnitt durch einen Rastzapfen (stark vergrößert)", fontsize=12)
z0 = BACK + PAD
ax.add_patch(Rectangle((-6, 0), 12, BACK, fc="#2e7d4f", ec="k"))
ax.add_patch(Rectangle((-3, BACK), 6, PAD, fc="#2e7d4f", ec="k"))
ax.add_patch(Rectangle((-PEG / 2, z0), PEG, PCB + .1, fc="#ef6c00", ec="k"))
ax.add_patch(MPoly([(-BARB / 2, z0 + PCB + .1), (BARB / 2, z0 + PCB + .1), (PEG / 2 - .25, z0 + PCB + 1), (-PEG / 2 + .25, z0 + PCB + 1)], fc="#ef6c00", ec="k"))
ax.add_patch(Rectangle((-0.4, z0 - 3), .8, 6, fc="white", ec="none")); ax.text(0, z0 - 1.5, "Schlitz\n0,8", ha="center", fontsize=7)
ax.add_patch(Rectangle((-8, z0), 5 - .0 + 0, PCB, fc="#e53935", ec="k")); ax.add_patch(Rectangle((HOLE / 2, z0), 7, PCB, fc="#e53935", ec="k"))
ax.add_patch(Rectangle((-8, z0 + PCB), 5, PNH - PCB, fc="#90caf9", ec="k")) ; ax.add_patch(Rectangle((-6, H - LID), 12, LID, fc="#f2c14e", ec="k"))
ax.text(8, z0 + .8, "Platine (Loch 3,0)", fontsize=9); ax.text(8, z0 + 3, "Rastnase 3,5 hält die Platine", fontsize=9, color="#ef6c00"); ax.text(8, 4, "Auflage 7 mm", fontsize=9, color="w")
ax.text(-8, H - 0.5, "Deckel", fontsize=9)
ax.set_xlim(-10, 22); ax.set_ylim(-1, H + 2)

fig.text(.02, .005, "Platine von oben auf die Zapfen drücken (Bauteil-Seite nach oben). Kabel vorher von unten durch die Löcher stecken und oben verlöten (Draht bündig abschneiden).", fontsize=9.5)
fig.savefig("einbauskizze_v2.png"); fig.savefig("einbauskizze_v2.svg"); print("ok")
