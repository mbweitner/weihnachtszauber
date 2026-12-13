// Weihnachtszauber – Zauberstab V2 (für Kleinkinder), Maße in mm
// Änderungen gegenüber V1: längerer Griff, runde Spitzen und Kanten, PN532 rastet auf zwei Zapfen ein (kein Kleben),
// engere Passungen. Druck: Neptune 4 Plus, 0,4-mm-Düse, 0,2 mm Schichthöhe, PETG empfohlen (Rastzapfen!).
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

/* [Griff] */
gw = 33; extra = 70;           // V1: extra = 30. Griff ist dadurch ca. 40 mm länger
gap = 4; endw = 3.2; top_wall = 2; grip_r = 8;
esp_d = 28;                    // Abstand ESP32-Fach vom oberen Griffende (Stern). Früher = extra (70): ESP lag direkt am Akku, für die Kabel war kein Platz.
usb_w = 10.4; usb_h = 4.4; usb_z0 = 2.4;

$fn = 48;

// ---------- Umriss mit runden Spitzen und Tälern ----------
r_in = R * r_ratio;
function star_pts() = [for (i = [0:9]) let (a = 90 + i * 36, rr = (i % 2 == 0) ? R : r_in) [rr * cos(a), rr * sin(a)]];
tip_x = R * cos(-54); tip_y = R * sin(-54);
slope = (-r_in - tip_y) / (0 - tip_x);
neck_y = -r_in - (gw/2) * abs(slope) - 0.5;
module raw2d() union() { polygon(star_pts()); translate([-gw/2, neck_y]) square([gw, -neck_y - r_in + 8]); }
module outline2d() offset(r = -r_val) offset(delta = r_val) offset(r = r_tip) offset(delta = -r_tip) raw2d();
module interior2d() offset(delta = -wall) outline2d();

// Körper mit gerundeter Unterkante (Viertelkreis in Stufen, Schicht für Schicht druckbar)
module rounded_bottom(h, r = fil, n = 6) {
  for (i = [0:n-1]) let (z0 = i * r / n, zm = z0 + r / (2 * n), ins = r - sqrt(r*r - (r - zm) * (r - zm)))
    translate([0, 0, z0]) linear_extrude(r / n + 0.005) offset(delta = -ins) children();
  translate([0, 0, r]) linear_extrude(h - r) children();
}

// ---------- Stern ----------
pw = pn[0] + 2 * c_board; ph = pn[1] + 2 * c_board;
z_pcb = back_t + pad_h;                       // Unterkante der Platine
peg_l = 12; peg_t = 8; peg_w = 20;           // Zapfen Griff -> Kragen

module rastzapfen(p) {
  translate([p[0], p[1], 0]) difference() {
    union() {
      cylinder(d = 6, h = z_pcb);                                    // Auflage unter der Platine
      cylinder(d = peg_d, h = z_pcb + pn_pcb + 0.05);               // Zapfen durch das Loch
      translate([0, 0, z_pcb + pn_pcb + 0.05]) cylinder(d1 = barb_d, d2 = 2.2, h = barb_h);   // Rastnase, Unterkante liegt direkt auf der Platine
    }
    translate([-slot_w/2, -5, z_pcb - 3]) cube([slot_w, 10, 10]);   // Schlitz bis unter die Platine
  }
}

module stern_boden() {
  difference() {
    union() {
      difference() {
        rounded_bottom(H - lid_t) outline2d();
        translate([0, 0, back_t]) linear_extrude(H) interior2d();
      }
      rastzapfen(hole1); rastzapfen(hole2);
      // Auflagen und Anschläge an den beiden anderen Ecken
      for (c = [[-1, 1], [1, -1]]) translate([c[0] * pn[0]/2, c[1] * pn[1]/2, 0]) {
        translate([c[0] > 0 ? -5 : 0, c[1] > 0 ? -5 : 0, 0]) cube([5, 5, z_pcb]);
        translate([c[0] > 0 ? c_board : -c_board - 2.2, c[1] > 0 ? c_board : -c_board - 2.2, 0]) cube([2.2, 2.2, z_pcb + pn_pcb + 1.5]);
      }
    }
    translate([-(peg_w + 0.4)/2, neck_y - 1, (H - lid_t - peg_t)/2 - 0.2]) cube([peg_w + 0.4, peg_l + 3, peg_t + 0.4]);
  }
}

module stern_deckel() {
  rounded_bottom(lid_t) outline2d();
  // Niederhalter: zwei Rippen drücken die Platine an den beiden freien Ecken auf die Auflagen (kein Wackeln)
  for (c = [[-1, 1], [1, -1]]) translate([c[0] * (pn[0]/2 - 2.5) - 1.7, c[1] * (pn[1]/2 - 2.5) - 1.7, lid_t - 0.01])
    cube([3.4, 3.4, (H - lid_t) - (z_pcb + pn_pcb) + 0.01]);
  translate([0, 0, lid_t]) linear_extrude(lip_h) difference() {
    offset(delta = -(wall + tol)) outline2d();
    offset(delta = -(wall + tol + 2)) outline2d();
  }
}

// ---------- Griff ----------
iw = gw - 2 * wall;
esp_y = esp[0] + 2 * c_len; bat_y = bat[1] + 2 * c_len; tp_y = tp[1] + 2 * c_len;
d_esp = esp_d; d_bat = extra + esp_y + gap;   // Akku und TP4056 bleiben an ihrem Platz, nur der ESP32 rückt Richtung Stern -> Außenmaße und Deckel unverändert
d_tp = d_bat + bat_y + gap;
inner_l = d_tp + tp_y; total_l = top_wall + inner_l + endw;

module grip2d() hull() {   // oben schmal wie der Kragen (Radius r_tip), unten kräftig gerundet
  translate([-gw/2 + grip_r, -total_l + grip_r]) circle(r = grip_r);
  translate([ gw/2 - grip_r, -total_l + grip_r]) circle(r = grip_r);
  translate([-gw/2 + r_tip, -r_tip]) circle(r = r_tip);
  translate([ gw/2 - r_tip, -r_tip]) circle(r = r_tip);
}

module griff() {
  ex = iw/2 - c_board;
  difference() {
    union() {
      difference() {
        rounded_bottom(H - lid_t) grip2d();
        translate([-iw/2, -(total_l - endw), back_t]) cube([iw, total_l - endw - top_wall, H]);
      }
      translate([-peg_w/2, 0, (H - lid_t - peg_t)/2]) difference() {
        cube([peg_w, peg_l, peg_t]);
        translate([1.6, -1, 1.6]) cube([peg_w - 3.2, peg_l + 2, peg_t - 3.2]);
      }
      // Anschlagleisten vor/hinter den Bauteilen
      for (d = [d_esp - 1.2, d_esp + esp_y, d_bat - 1.2, d_bat + bat_y, d_tp - 1.2])
        translate([-iw/2, -(top_wall + d) - 1.2, back_t - 0.01]) cube([iw, 1.2, 2]);
      // Klemmrippen: Akku sitzt mit ca. 0,2 mm Luft je Seite, ESP32 und TP4056 ebenso
      bw = (iw - bat[0] - 0.4) / 2;
      for (sx = [-1, 1]) translate([sx > 0 ? iw/2 - bw : -iw/2, -(top_wall + d_bat + bat_y/2) - 6, back_t - 0.01]) cube([bw, 12, 6]);
      ew = iw - esp[1] - 0.4;      // ESP32: USB-C an +x-Wand, links Rippe
      translate([-iw/2, -(top_wall + d_esp + esp_y/2) - 5, back_t - 0.01]) cube([ew, 10, 5]);
      translate([-iw/2 + tp[0] + 0.4 + 0.4, -(top_wall + d_tp + tp_y/2) - 5, back_t - 0.01]) cube([0.9, 10, 5]);
    }
    translate([-peg_w/2 + 1.6, -top_wall - 0.1, (H - lid_t - peg_t)/2 + 1.6]) cube([peg_w - 3.2, top_wall + 0.2, peg_t - 3.2]);
    ey = -(top_wall + d_esp + esp_y/2);
    translate([iw/2 - 0.1, ey - usb_w/2, usb_z0]) cube([wall + 1, usb_w, usb_h]);
    translate([gw/2 - 1.0, ey - 7, usb_z0 - 1.5]) cube([2, 14, usb_h + 3]);
    tx = -iw/2 + c_board + tp[0]/2;
    translate([tx - usb_w/2, -total_l - 1, usb_z0]) cube([usb_w, endw + 2, usb_h]);
    translate([tx - 7, -total_l - 1, usb_z0 - 1.5]) cube([14, 2.2, usb_h + 3]);
    sw_x = iw/2 - (iw - tp[0] - 2 * c_board)/2;
    translate([sw_x - 3.2, -total_l - 1, back_t + 0.9]) cube([6.4, endw + 2, 2.4]);
    translate([sw_x - 6, -total_l - 1, back_t - 0.1]) cube([12, 2.2, 5]);
  }
}

module griff_deckel() {
  rounded_bottom(lid_t) grip2d();
  translate([0, 0, lid_t]) linear_extrude(lip_h) difference() {
    translate([-iw/2 + tol, -(total_l - endw) + tol]) square([iw - 2*tol, total_l - endw - top_wall - 2*tol]);
    translate([-iw/2 + tol + 2, -(total_l - endw) + tol + 2]) square([iw - 2*tol - 4, total_l - endw - top_wall - 2*tol - 4]);
  }
}

// ---------- Attrappen (Prüfung/Ansicht) ----------
module attr_stern() {
  // Platine (ohne Bauteile) mit Löchern + Bauteilblock darüber
  difference() {
    translate([-pn[0]/2, -pn[1]/2, z_pcb]) cube([pn[0], pn[1], pn_pcb]);
    for (h = [hole1, hole2]) translate([h[0], h[1], z_pcb - 1]) cylinder(d = hole_d, h = pn_pcb + 2);
  }
  difference() {   // Bauteile (Chip, DIP-Schalter usw.) als Block, Lochringe bleiben frei
    translate([-pn[0]/2 + 6, -pn[1]/2 + 6, z_pcb + pn_pcb]) cube([pn[0] - 12, pn[1] - 12, pn[2] - pn_pcb]);
    for (h = [hole1, hole2]) translate([h[0], h[1], z_pcb]) cylinder(d = 7, h = 10);
  }
}
module attr_griff() {
  ey = -(top_wall + d_esp + esp_y/2);
  translate([iw/2 - esp[1], ey - esp[0]/2, back_t]) cube([esp[1], esp[0], esp[2]]);
  translate([-bat[0]/2, -(top_wall + d_bat + c_len + bat[1]), back_t]) cube(bat);
  translate([-iw/2 + c_board, -(top_wall + d_tp + c_len + tp[1]), back_t]) cube(tp);
}

// Probedruck der Rastzapfen (ca. 10 Minuten): Platte mit den beiden Zapfen im Lochabstand, Platine probeweise aufdrücken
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
  translate([0, neck_y, 0]) { color("#8b5a2b") griff(); color("#c62828") attr_griff(); }
}
