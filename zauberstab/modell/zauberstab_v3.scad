// Weihnachtszauber – Zauberstab V3 "schlank" (für Kleinkinder), Maße in mm
// V3: Akku und ESP32 liegen im verlängerten Hals direkt unter dem Stern, der Griff enthält nur noch die Ladeplatine
// und den Schalter und ist nur 22 x 10 mm dünn. PN532 rastet auf zwei Zapfen ein (kein Kleben). Druck: Neptune 4 Plus, 0,4-mm-Düse, 0,2 mm Schichthöhe, PETG empfohlen (Rastzapfen!).
// Teile (per -D part="…"): stern_boden, stern_deckel, griff, griff_deckel, alles (nur Ansicht), pruefkoerper (Test der Rastzapfen)
// Bei Kleinkindern: Deckel und Griffzapfen KLEBEN (Sekundenkleber), damit sich nichts öffnen lässt (Akku!).
part = "alles";

/* [Bauteile: gemessen] */
pn   = [40.6, 42.8, 4.0];      // PN532: Breite x Höhe (Foto-Ansicht) x Gesamthöhe inkl. Bauteile
pn_pcb = 1.6;                  // Platinendicke (angenommen), Bauteile ragen darüber (Seite mit Chip/DIP-Schalter zeigt zum Deckel)
esp  = [18.2, 24.6, 4.1];      // ESP32-C3 SuperMini (Länge inkl. USB-C)
bat  = [25.5, 27.5, 8.2];      // Akku
tp   = [17.2, 28.2, 4.3];      // TP4056 (Länge inkl. USB-C)
sw_len = 8.6; sw_w = 3.9;      // Schiebeschalter

/* [PN532-Befestigungslöcher] Maße aus dem Foto (±0,5 mm): bitte mit dem Messschieber prüfen! */
hole_d = 3.0;                  // Lochdurchmesser
// Lochmitten relativ zur Platinenmitte, Ansicht von der Bauteilseite (wie im Foto), Platine so gedreht, dass die Pads (SCL/SDA/VCC/GND) zum Griff zeigen
hole1 = [-12.2, -14.2];
hole2 = [ 13.4,  14.2];
peg_d = 2.75;                  // Zapfen (Loch minus 0,25: kaum Spiel)
barb_d = 3.7;                  // Rastnase (Loch plus 0,7: klickt hörbar ein)
slot_w = 0.6;                  // Schlitz im Zapfen (macht ihn federnd)
barb_h = 1.2;

/* [Spiel] */
c_board = 0.5;                 // Luft um Platinen/Akku (V1: 0,8 war etwas locker)
c_len   = 0.4;
tol     = 0.25;                // Deckel-Steckrand

/* [Stern] */
R = 70; r_ratio = 0.54;        // Spitzen werden abgerundet, dadurch wirkt er etwa so groß wie V1
r_tip = 3.5;                   // Rundung der Spitzen (Kleinkind: nichts Spitzes)
r_val = 3;                     // Rundung der Täler
wall = 2.4; back_t = 2; lid_t = 2; H = 16;
pad_h = 7;                     // Platine liegt auf 7 mm hohen Auflagen -> Bauteile 1 mm unter dem Deckel
lip_h = 2.0;
fil = 1.8;                     // Rundung der äußeren Kante (Boden und Deckelfront)

/* [Hals und Griff] */
gw = 33;                       // Hals (Akku + ESP32 liegen hier, im Stern verlängert), Innenbreite 28,2
hw = 22.4;                     // schlanker Griff: Breite (Innenbreite 18,4)
hh = 10;                       // schlanker Griff: Dicke (Innenhöhe 6)
hwall = 2.0;                   // Wand im schlanken Griff
gap = 4; endw = 3.2; top_wall = 2; grip_r = 8;
taper = 14;                    // Übergang Hals -> Griff
extra_h = 70;                  // Länge des Griffs ohne TP4056 (Griff ist ca. 105 mm lang)
usb_w = 10.4; usb_h = 4.4; usb_z0 = 2.2;

$fn = 48;

// ---------- Umriss: Stern + Hals (33 breit) + Verjüngung auf Griffbreite ----------
r_in = R * r_ratio;
function star_pts() = [for (i = [0:9]) let (a = 90 + i * 36, rr = (i % 2 == 0) ? R : r_in) [rr * cos(a), rr * sin(a)]];
iw = gw - 2 * wall;                      // Innenbreite Hals
esp_y = esp[0] + 2 * c_len;              // ESP32 liegt quer (24,6 in x), Breite 18,2 in y
bat_y = bat[1] + 2 * c_len;
y_e0  = -(pn[1]/2 + c_board + 3.5);      // Oberkante ESP32 (3,5 mm unter der PN532-Platine)
y_b0  = y_e0 - esp_y - gap;              // Oberkante Akku
y_win = y_b0 - bat_y - 2;                // Innenkante unten (Ende des breiten Halses)
y_w   = y_win - wall;                    // Außenkante unten
y_t   = y_w - taper;                     // Ende der Verjüngung = Ansatz des Griffs
module raw2d() union() {
  polygon(star_pts());
  translate([-gw/2, y_w]) square([gw, -r_in + 8 - y_w]);
  polygon([[-gw/2, y_w + 0.01], [gw/2, y_w + 0.01], [hw/2, y_t], [-hw/2, y_t]]);
}
module outline2d() offset(r = -r_val) offset(delta = r_val) offset(r = r_tip) offset(delta = -r_tip) raw2d();
module interior2d() offset(delta = -wall) outline2d();

module rounded_bottom(h, r = fil, n = 6) {
  for (i = [0:n-1]) let (z0 = i * r / n, zm = z0 + r / (2 * n), ins = r - sqrt(r*r - (r - zm) * (r - zm)))
    translate([0, 0, z0]) linear_extrude(r / n + 0.005) offset(delta = -ins) children();
  translate([0, 0, r]) linear_extrude(h - r) children();
}

// ---------- Stern mit Hals ----------
pw = pn[0] + 2 * c_board; ph = pn[1] + 2 * c_board;
z_pcb = back_t + pad_h;
// Zapfen zum Griff: 14 x 5,6 (hohl 10,8 x 2,4 für die Kabel), Griff liegt mittig in der Dicke des Halses
peg_w = 14; peg_t = 5.6; peg_l = 10;
z_mid = H / 2;

module rastzapfen(p) {
  translate([p[0], p[1], 0]) difference() {
    union() {
      cylinder(d = 6, h = z_pcb);
      cylinder(d = peg_d, h = z_pcb + pn_pcb + 0.05);
      translate([0, 0, z_pcb + pn_pcb + 0.05]) cylinder(d1 = barb_d, d2 = 2.2, h = barb_h);
    }
    translate([-slot_w/2, -5, z_pcb - 3]) cube([slot_w, 10, 10]);
  }
}

module stern_boden() {
  ex = iw/2;
  difference() {
    union() {
      difference() {
        rounded_bottom(H - lid_t) outline2d();
        translate([0, 0, back_t]) linear_extrude(H) interior2d();
      }
      rastzapfen(hole1); rastzapfen(hole2);
      for (c = [[-1, 1], [1, -1]]) translate([c[0] * pn[0]/2, c[1] * pn[1]/2, 0]) {
        translate([c[0] > 0 ? -5 : 0, c[1] > 0 ? -5 : 0, 0]) cube([5, 5, z_pcb]);
        translate([c[0] > 0 ? c_board : -c_board - 2.2, c[1] > 0 ? c_board : -c_board - 2.2, 0]) cube([2.2, 2.2, z_pcb + pn_pcb + 1.5]);
      }
      // Anschlagleisten und Klemmrippen für ESP32 und Akku (Hals)
      ey = y_e0 - esp_y/2;
      for (y = [y_e0 - esp_y - 1.2, y_b0, y_b0 - bat_y - 1.2]) translate([-iw/2, y, back_t - 0.01]) cube([iw, 1.2, 2]);
      bw = (iw - bat[0] - 0.4) / 2;
      for (sx = [-1, 1]) translate([sx > 0 ? iw/2 - bw : -iw/2, y_b0 - bat_y/2 - 6, back_t - 0.01]) cube([bw, 12, 6]);
      ew = iw - esp[1] - 0.4;
      translate([-iw/2, ey - 5, back_t - 0.01]) cube([ew, 10, 5]);
    }
    // USB-C-Fenster des ESP32 in der Seitenwand (+x) mit Mulde
    translate([iw/2 - 0.1, y_e0 - esp_y/2 - usb_w/2, usb_z0 + 0.2]) cube([wall + 3, usb_w, usb_h]);
    translate([iw/2 + wall - 1.0, y_e0 - esp_y/2 - 7, usb_z0 - 1.3]) cube([3, 14, usb_h + 3]);
    // Öffnung für den Griffzapfen unten
    translate([-(peg_w + 0.4)/2, y_t - 1, z_mid - (peg_t + 0.4)/2]) cube([peg_w + 0.4, peg_l + 3, peg_t + 0.4]);
  }
}

module stern_deckel() {
  rounded_bottom(lid_t) outline2d();
  for (c = [[-1, 1], [1, -1]]) translate([c[0] * (pn[0]/2 - 2.5) - 1.7, c[1] * (pn[1]/2 - 2.5) - 1.7, lid_t - 0.01])
    cube([3.4, 3.4, (H - lid_t) - (z_pcb + pn_pcb) + 0.01]);
  translate([0, 0, lid_t]) linear_extrude(lip_h) difference() {
    offset(delta = -(wall + tol)) outline2d();
    offset(delta = -(wall + tol + 2)) outline2d();
  }
}

// ---------- Schlanker Griff (nur Ladeplatine und Schalter) ----------
hiw = hw - 2 * hwall;                    // Innenbreite 18,4
hin = hh - back_t - lid_t;               // Innenhöhe 6
tp_len = tp[1] + 2 * c_len;
d_tp = extra_h;                          // Beginn der Ladeplatine unter der Innenkante oben
d_sw = 24;                               // Mitte des Schalters
h_total = top_wall + d_tp + tp_len + endw;

module grip2d() hull() {
  translate([-hw/2 + grip_r, -h_total + grip_r]) circle(r = grip_r);
  translate([ hw/2 - grip_r, -h_total + grip_r]) circle(r = grip_r);
  translate([-hw/2 + r_tip, -r_tip]) circle(r = r_tip);
  translate([ hw/2 - r_tip, -r_tip]) circle(r = r_tip);
}

module griff() {
  difference() {
    union() {
      difference() {
        rounded_bottom(hh - lid_t) grip2d();
        translate([-hiw/2, -(h_total - endw), back_t]) cube([hiw, h_total - endw - top_wall, hh]);
      }
      // Zapfen (mittig in der Dicke des Griffs)
      translate([-peg_w/2, 0, (hh - peg_t)/2]) difference() {
        cube([peg_w, peg_l, peg_t]);
        translate([1.6, -1, 1.6]) cube([peg_w - 3.2, peg_l + 2, peg_t - 3.2]);
      }
      // Anschlag oben und unten an der Ladeplatine, Rippe seitlich
      for (d = [d_tp - 1.2]) translate([-hiw/2, -(top_wall + d) - 1.2, back_t - 0.01]) cube([hiw, 1.2, 2]);
      translate([hiw/2 - (hiw - tp[0] - 0.4), -(top_wall + d_tp + tp_len/2) - 5, back_t - 0.01]) cube([hiw - tp[0] - 0.4, 10, 3]);
    }
    translate([-peg_w/2 + 1.6, -top_wall - 0.1, (hh - peg_t)/2 + 1.6]) cube([peg_w - 3.2, top_wall + 0.2, peg_t - 3.2]);
    // USB-C der Ladeplatine durch die Endwand (Mulde außen)
    tx = -hiw/2 + 0.2 + tp[0]/2;
    translate([tx - usb_w/2, -h_total - 1, usb_z0]) cube([usb_w, endw + 2, usb_h - 0.6]);
    translate([tx - 7, -h_total - 1, usb_z0 - 1.2]) cube([14, 2.2, usb_h + 1.5]);
    // Schiebeschalter in der Seitenwand (+x), Hebel schaut heraus
    translate([hiw/2 - 0.1, -(top_wall + d_sw) - 3.2, back_t + 1.6]) cube([hwall + 1, 6.4, 2.2]);
    translate([hw/2 - 1.0, -(top_wall + d_sw) - 6, back_t + 0.4]) cube([2, 12, 4.2]);
  }
}

module griff_deckel() {
  rounded_bottom(lid_t) grip2d();
  translate([0, 0, lid_t]) linear_extrude(lip_h - 0.5) difference() {
    translate([-hiw/2 + tol, -(h_total - endw) + tol]) square([hiw - 2*tol, h_total - endw - top_wall - 2*tol]);
    translate([-hiw/2 + tol + 1.6, -(h_total - endw) + tol + 1.6]) square([hiw - 2*tol - 3.2, h_total - endw - top_wall - 2*tol - 3.2]);
  }
}

// ---------- Attrappen (Prüfung/Ansicht) ----------
module attr_stern() {
  difference() {
    translate([-pn[0]/2, -pn[1]/2, z_pcb]) cube([pn[0], pn[1], pn_pcb]);
    for (h = [hole1, hole2]) translate([h[0], h[1], z_pcb - 1]) cylinder(d = hole_d, h = pn_pcb + 2);
  }
  difference() {
    translate([-pn[0]/2 + 6, -pn[1]/2 + 6, z_pcb + pn_pcb]) cube([pn[0] - 12, pn[1] - 12, pn[2] - pn_pcb]);
    for (h = [hole1, hole2]) translate([h[0], h[1], z_pcb]) cylinder(d = 7, h = 10);
  }
  translate([iw/2 - esp[1], y_e0 - esp_y/2 - esp[0]/2, back_t]) cube([esp[1], esp[0], esp[2]]);   // ESP32
  translate([-bat[0]/2, y_b0 - c_len - bat[1], back_t]) cube(bat);                                    // Akku
}
module attr_griff() {
  translate([-hiw/2 + 0.2, -(top_wall + d_tp + c_len + tp[1]), back_t]) cube(tp);                    // TP4056
  translate([hiw/2 - 3.7, -(top_wall + d_sw) - 4.3, back_t + 1.0]) cube([3.7, 8.6, 3.9]);            // Schalter
}

module pruefkoerper() {
  translate([-22, -22, 0]) cube([44, 44, 1.2]);
  rastzapfen(hole1); rastzapfen(hole2);
}

if (part == "stern_boden") stern_boden();
else if (part == "stern_deckel") stern_deckel();
else if (part == "griff") griff();
else if (part == "griff_deckel") griff_deckel();
else if (part == "pruefkoerper") pruefkoerper();
else if (part == "attr_stern") attr_stern();
else if (part == "attr_griff") attr_griff();
else {
  color("#2e7d4f") stern_boden();
  color("#1565c0") attr_stern();
  translate([0, y_t, z_mid - hh/2]) { color("#8b5a2b") griff(); color("#c62828") attr_griff(); }
}
