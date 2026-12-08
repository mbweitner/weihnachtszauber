// Weihnachtszauber – Zauberstab (parametrisch, Maße in mm)
// Teile (per -D part="…" oder im Customizer wählen):
//   stern_boden   Stern mit Kragen, nimmt PN532 (NFC-Antenne), LED, Vibrationsmotor auf
//   stern_deckel  dünne Frontplatte (liegt beim Scannen am Sticker) – flach gedruckt
//   griff         Griffschale mit Platz für ESP32-C3, LiPo, Ladeplatine, Schalter
//   griff_deckel  Deckel für den Griff
//   alles         Gesamtansicht (nur zur Ansicht, nicht drucken)
part = "alles";

/* [Stern] */
R        = 64;     // Außenradius der Spitzen (Stern ist 2·R·0,95 breit)
r_ratio  = 0.54;   // Tal-Radius / Spitzen-Radius (größer = „dicker" Stern)
wall     = 2.4;    // Wandstärke
back_t   = 2;      // Boden
lid_t    = 2;      // Deckel (dünn lassen, sonst sinkt die NFC-Reichweite!)
H        = 16;     // Gesamtdicke von Stern und Griff

/* [PN532-Modul (Elechouse V3, 43 x 40,4 mm)] */
pn_w = 43.0; pn_h = 40.6; pn_gap = 0.5;
pn_pad = 3;        // Auflage unter dem Board (Platz für Stiftleisten/Bauteile)

/* [Griff] */
gw = 30;           // Breite
gl_extra = 35;     // zusätzliche Griffländge (zum Festhalten)
// Bauteile (Länge entlang des Griffs / Breite)
esp_l = 18.0; esp_w = 22.5;           // ESP32-C3 SuperMini (quer eingebaut, USB-C zeigt zur Seitenwand)
bat_l = 36;   bat_w = 25.5;           // LiPo 502535 (5 x 25 x 35 mm) mit Luft
tp_l  = 27;   tp_w  = 17.5;           // TP4056-Ladeplatine mit USB-C
gap   = 6;                            // Abstand zwischen den Bauteilen (Schraubdome)

/* [Schrauben] M2,5 x 8 Blechschrauben */
screw_pilot = 2.1; screw_hole = 2.8; post_d = 6;

/* [Sonstiges] */
led_d = 5.2;       // 5-mm-LED (WS2812B „5 mm" Durchsteck) oder Lichtleiter
tol = 0.25;

$fn = 48;

// ---------- Stern-Umriss ----------
r_in = R * r_ratio;
function star_pts() = [for (i = [0:9]) let (a = 90 + i * 36, rr = (i % 2 == 0) ? R : r_in) [rr * cos(a), rr * sin(a)]];
module star2d() polygon(star_pts());

// Kragen im unteren Tal (füllt die Lücke zwischen den unteren Zacken, Anschluss für den Griff)
collar_len = 16;                          // wie weit der Kragen unter das Tal reicht
// Unterkante des Kragens: so tief, dass die Griffecken nicht in die unteren Zacken ragen
tip_x = R * cos(-54); tip_y = R * sin(-54);
slope = (-r_in - tip_y) / (0 - tip_x);    // dy/dx der Kante vom Tal zur rechten unteren Spitze (positiv)
neck_y = -r_in - (gw/2) * abs(slope) - 0.5; // Unterkante des Kragens (y)
module collar2d() translate([-gw/2, neck_y]) square([gw, -neck_y - r_in + 8]);
module outline2d() union() { star2d(); collar2d(); }
module interior2d() offset(delta = -wall) outline2d();

// Schraubdome in den Spitzen (nicht oben: dort sitzt die LED)
post_r = R * 0.72;
post_angles = [18, 162, 234, 306];
led_pos = [0, R * 0.81];

// Öffnung im Kragen für den Griffzapfen (20 x 8)
peg_w = 20; peg_t = 8; peg_l = 12;

module posts(h, d, hole = 0) {
  for (a = post_angles) translate([post_r * cos(a), post_r * sin(a), 0]) difference() {
    cylinder(d = d, h = h);
    if (hole > 0) translate([0, 0, h - 10]) cylinder(d = hole, h = 10.1);
  }
}

module stern_boden() {
  difference() {
    union() {
      difference() {
        linear_extrude(H - lid_t) outline2d();
        translate([0, 0, back_t]) linear_extrude(H) interior2d();
      }
      // Schraubdome
      intersection() { translate([0, 0, 0]) posts(H - lid_t, post_d, screw_pilot); linear_extrude(H) outline2d(); }
      // Auflage und Eckhalter für das PN532-Board
      for (sx = [-1, 1], sy = [-1, 1]) translate([sx * (pn_w/2 + pn_gap), sy * (pn_h/2 + pn_gap), 0]) {
        // Eckklotz außen um das Board (Wand 3 mm), 8 mm hoch
        translate([sx > 0 ? 0 : -3, sy > 0 ? 0 : -3, 0]) cube([3, 3, back_t + pn_pad + 6]);
        // Auflagefläche unter dem Board
        translate([sx > 0 ? -7 : -1, sy > 0 ? -7 : -1, 0]) cube([8, 8, back_t + pn_pad]);
      }
    }
    // Öffnung für den Zapfen des Griffs (unten im Kragen)
    translate([-(peg_w + 0.4)/2, neck_y - 1, back_t + (H - lid_t - back_t - peg_t - 0.4)/2])
      cube([peg_w + 0.4, peg_l + 1 + 2, peg_t + 0.4]);
  }
}

module stern_deckel() {
  difference() {
    linear_extrude(lid_t) outline2d();
    translate([led_pos[0], led_pos[1], -1]) cylinder(d = led_d, h = lid_t + 2);
    for (a = post_angles) translate([post_r * cos(a), post_r * sin(a), -1]) cylinder(d = screw_hole, h = lid_t + 2);
    for (a = post_angles) translate([post_r * cos(a), post_r * sin(a), lid_t - 0.9]) cylinder(d1 = screw_hole, d2 = 5.2, h = 1);
  }
}

// ---------- Griff ----------
top_wall = 2;
// Positionen entlang des Griffs (y nach unten, 0 = Innenkante oben)
y_esp = gl_extra;
y_bat = y_esp + esp_l + gap;
y_tp  = y_bat + bat_l + gap;
inner_l = y_tp + tp_l + 1;
total_l = inner_l + top_wall + 3; // + Endwand
boss_y = [gl_extra - 3, y_bat - gap/2, y_tp - gap/2];

module rrect(w, l, r = 4) { translate([-w/2 + r, r]) offset(r = r) square([w - 2*r, l - 2*r]); }

// Griff: lokal liegt die Öffnung nach +z, Länge nach -y; y = 0 ist die Oberkante (Ansatz am Stern)
module griff() {
  difference() {
    union() {
      difference() {
        // Außenform
        translate([0, 0, 0]) linear_extrude(H - lid_t) translate([0, -total_l]) rrect(gw, total_l, 4);
        // Innenraum
        translate([-(gw - 2*wall)/2, -(total_l - 3), back_t]) cube([gw - 2*wall, total_l - 3 - top_wall, H]);
      }
      // Zapfen oben
      translate([-peg_w/2, 0, (H - lid_t - peg_t)/2 + 0.0]) difference() {
        cube([peg_w, peg_l, peg_t]);
        translate([1.6, -1, 1.6]) cube([peg_w - 3.2, peg_l + 2, peg_t - 3.2]);
      }
      // Schraubdome in den Seitenwänden
      intersection() {
        linear_extrude(H - lid_t) translate([0, -total_l]) rrect(gw, total_l, 4);
        for (sx = [-1, 1], y = boss_y) translate([sx * (gw/2 - wall + 0.5), -(top_wall + y), 0]) difference() {
          cylinder(d = post_d, h = H - lid_t);
          translate([0, 0, H - lid_t - 10]) cylinder(d = screw_pilot, h = 10.1);
        }
      }
    }
    // Zapfenöffnung in der oberen Wand (Kabel)
    translate([-peg_w/2 + 1.6, -top_wall - 0.1, (H - lid_t - peg_t)/2 + 1.6]) cube([peg_w - 3.2, top_wall + 0.2, peg_t - 3.2]);
    // Endwand unten: USB-C der Ladeplatine (links) und Schalter (rechts)
    translate([-gw/2 + wall + 1.5, -total_l - 1, back_t + 1.5]) cube([9.6, 5, 3.8]);          // USB-C-Schlitz
    translate([gw/2 - wall - 11, -total_l - 1, back_t + 2]) cube([8.6, 5, 3.8]);              // Schiebeschalter
    // USB-C des ESP32 (Seitenwand, zum Nachflashen) – wird hier nur markiert
    translate([gw/2 - wall - 1, -(top_wall + y_esp + esp_l/2) - 4.5, back_t + 0.5]) cube([wall + 2, 9.4, 3.8]);
  }
  // Halter: Stege für ESP32 und Ladeplatine
  for (y = [y_esp, y_esp + esp_l]) translate([-esp_w/2 - 1, -(top_wall + y) - 0.6, back_t]) cube([esp_w + 2, 1.2, 1.5]);
}

module griff_deckel() {
  difference() {
    linear_extrude(lid_t) translate([0, -total_l]) rrect(gw, total_l, 4);
    for (sx = [-1, 1], y = boss_y) translate([sx * (gw/2 - wall + 0.5), -(top_wall + y), -1]) cylinder(d = screw_hole, h = lid_t + 2);
    for (sx = [-1, 1], y = boss_y) translate([sx * (gw/2 - wall + 0.5), -(top_wall + y), lid_t - 0.9]) cylinder(d1 = screw_hole, d2 = 5.2, h = 1);
  }
}

// ---------- Ausgabe ----------
if (part == "stern_boden") stern_boden();
else if (part == "stern_deckel") stern_deckel();
else if (part == "griff") griff();
else if (part == "griff_deckel") griff_deckel();
else {
  color("#2e7d4f") stern_boden();
  color("#f2c14e", 0.6) translate([0, 0, H - lid_t]) stern_deckel();
  color("#8b5a2b") translate([0, neck_y, 0]) griff();
  color("#f2c14e", 0.6) translate([0, neck_y, H - lid_t]) griff_deckel();
}
