// Weihnachtszauber – Zauberstab (parametrisch, Maße in mm)
// Gemessene Bauteile (Maurice, 10.12.) stehen unten unter "Bauteile". Druck: Neptune 4 Plus, 0,4-mm-Düse.
// Teile (per -D part="…" oder im Customizer wählen):
//   stern_boden   Stern mit Kragen, nimmt das PN532-Modul (NFC-Antenne) auf
//   stern_deckel  dünne Frontplatte (liegt beim Scannen am Sticker), steckt mit Rand ein
//   griff         Griffschale für ESP32-C3, Akku, Ladeplatine, Schalter
//   griff_deckel  Deckel für den Griff
//   alles         Gesamtansicht mit Bauteilen (nur zur Ansicht, nicht drucken)
// Keine Schrauben: Deckel stecken per Reibung ein (Tropfen Sekundenkleber), Elektronik wird geklebt.
part = "alles";

/* [Bauteile: gemessen] Breite x Länge x Höhe */
// PN532-Modul (Länge in x, Breite in y)
pn   = [42.8, 40.6, 4.0];
// ESP32-C3 SuperMini: Länge inkl. USB-C-Anschluss
esp  = [18.2, 24.6, 4.1];
// Akku
bat  = [25.5, 27.5, 8.2];
// TP4056-Ladeplatine: Länge inkl. USB-C-Anschluss
tp   = [17.2, 28.2, 4.3];
// Schiebeschalter (Gehäuse ohne Hebel): Breite 3,9 / Länge 8,6 / Höhe 3,7; Hebel ragt auf 7,5 Gesamthöhe
sw   = [3.9, 8.6, 3.7]; sw_lever = 7.5;

/* [Spiel] */
c_board = 0.8;     // Luft je Seite um Platinen/Akku (Neptune 4 Plus druckt genau; 0,8 gibt Platz für Heißkleber/Kabel)
c_len   = 0.6;     // Luft je Ende in Längsrichtung
tol     = 0.25;    // Spiel am Steckrand der Deckel (zu lose: kleiner, zu fest: größer)

/* [Stern] */
R        = 66;     // Außenradius der Spitzen
r_ratio  = 0.54;   // Tal-Radius / Spitzen-Radius
wall     = 2.4;    // Wandstärke
back_t   = 2;      // Boden
lid_t    = 2;      // Deckelplatte (dünn lassen: NFC-Reichweite!)
H        = 16;     // Gesamtdicke von Stern und Griff (Innenhöhe = H - back_t - lid_t = 12)
pad_h    = 7;      // Auflage des PN532 über dem Boden -> Board liegt dicht unter dem Deckel (bessere Reichweite)
clip_w   = 2.5;    // Eckhalter außen um das PN532
lip_h    = 2.0;    // Höhe des Steckrands am Deckel

/* [Griff] */
gw = 33;           // Breite außen (Innenbreite = gw - 2*wall = 28,2)
extra = 30;        // Leerstrecke oben (Kabel, Griff zum Festhalten)
gap = 4;           // Abstand zwischen den Bauteilen
endw = 3.2;        // Endwand unten (USB-C-Schlitz, Schalter)
top_wall = 2;      // obere Wand am Zapfen
usb_w = 10.4; usb_h = 4.4; usb_z0 = 2.4;  // USB-C-Öffnung (Stecker 8,4 x 2,6; Luft für Kabelschuh)

$fn = 48;

// ---------- Stern-Umriss ----------
r_in = R * r_ratio;
function star_pts() = [for (i = [0:9]) let (a = 90 + i * 36, rr = (i % 2 == 0) ? R : r_in) [rr * cos(a), rr * sin(a)]];
module star2d() polygon(star_pts());

// Kragen im unteren Tal: füllt die Lücke zwischen den unteren Zacken, Anschluss für den Griff.
// Unterkante so tief, dass die Griffecken nicht in die unteren Zacken ragen.
tip_x = R * cos(-54); tip_y = R * sin(-54);
slope = (-r_in - tip_y) / (0 - tip_x);
neck_y = -r_in - (gw/2) * abs(slope) - 0.5;
module collar2d() translate([-gw/2, neck_y]) square([gw, -neck_y - r_in + 8]);
module outline2d() union() { star2d(); collar2d(); }
module interior2d() offset(delta = -wall) outline2d();

peg_w = 20; peg_t = 8; peg_l = 12;   // Zapfen Griff -> Kragen

// PN532-Tasche: Board + Luft, Auflagen in den Ecken, Eckhalter außen
pw = pn[0] + 2*c_board; ph = pn[1] + 2*c_board;
module stern_boden() {
  difference() {
    union() {
      difference() {
        linear_extrude(H - lid_t) outline2d();
        translate([0, 0, back_t]) linear_extrude(H) interior2d();
      }
      for (sx = [-1, 1], sy = [-1, 1]) translate([sx * pw/2, sy * ph/2, 0]) {
        // Auflage unter dem Board (7 x 7, von der Boardkante nach innen)
        translate([sx > 0 ? -7 : -0.01, sy > 0 ? -7 : -0.01, 0]) cube([7.01, 7.01, back_t + pad_h]);
        // Eckhalter außen um das Board bis knapp unter die Boardoberkante
        translate([sx > 0 ? 0 : -clip_w, sy > 0 ? 0 : -clip_w, 0]) cube([clip_w, clip_w, back_t + pad_h + pn[2] - 1.3]);
      }
    }
    // Öffnung für den Zapfen des Griffs (unten im Kragen)
    translate([-(peg_w + 0.4)/2, neck_y - 1, (H - lid_t - peg_t)/2 - 0.2])
      cube([peg_w + 0.4, peg_l + 3, peg_t + 0.4]);
  }
}

// Deckel: Platte liegt auf dem Druckbett, der Steckrand zeigt nach oben
module stern_deckel() {
  linear_extrude(lid_t) outline2d();
  translate([0, 0, lid_t]) linear_extrude(lip_h) difference() {
    offset(delta = -(wall + tol)) outline2d();
    offset(delta = -(wall + tol + 2)) outline2d();
  }
}

// ---------- Griff ----------
// y: 0 = Oberkante außen, nach unten negativ. d = Abstand unter der Innenkante oben.
iw = gw - 2*wall;                         // Innenbreite
d_esp = extra;                            // Beginn des ESP32 (Länge in y = esp[0] quer! siehe unten)
// ESP liegt quer (Länge 24,6 in x, USB-C zur +x-Seitenwand), Breite 18,2 in y
esp_y = esp[0] + 2*c_len;
bat_y = bat[1] + 2*c_len;                 // Akku: 27,5 lang in y, 25,5 breit in x
tp_y  = tp[1]  + 2*c_len;                 // TP4056 längs, USB-C zur Endwand
d_bat = d_esp + esp_y + gap;
d_tp  = d_bat + bat_y + gap;
inner_l = d_tp + tp_y;
total_l = top_wall + inner_l + endw;

module rrect(w, l, r = 4) { translate([-w/2 + r, r]) offset(r = r) square([w - 2*r, l - 2*r]); }

module griff() {
  tp_x0 = -iw/2;                          // TP4056 links
  sw_x  = iw/2 - (iw - tp[0] - 2*c_board)/2; // Mitte des freien Streifens rechts neben dem TP4056 (Schalter)
  difference() {
    union() {
      difference() {
        linear_extrude(H - lid_t) translate([0, -total_l]) rrect(gw, total_l, 4);
        translate([-iw/2, -(total_l - endw), back_t]) cube([iw, total_l - endw - top_wall, H]);
      }
      // Zapfen oben (hohl)
      translate([-peg_w/2, 0, (H - lid_t - peg_t)/2]) difference() {
        cube([peg_w, peg_l, peg_t]);
        translate([1.6, -1, 1.6]) cube([peg_w - 3.2, peg_l + 2, peg_t - 3.2]);
      }
      // Anschlagleisten (niedrig) vor und hinter jedem Bauteil
      for (d = [d_esp - 1.2, d_esp + esp_y, d_bat - 1.2, d_bat + bat_y, d_tp - 1.2])
        translate([-iw/2, -(top_wall + d) - 1.2, back_t - 0.01]) cube([iw, 1.2, 2]);
    }
    // Kabeldurchlass oben
    translate([-peg_w/2 + 1.6, -top_wall - 0.1, (H - lid_t - peg_t)/2 + 1.6]) cube([peg_w - 3.2, top_wall + 0.2, peg_t - 3.2]);
    // USB-C des ESP32 (Seitenwand +x) mit Mulde für den Kabelschuh
    ey = -(top_wall + d_esp + esp_y/2);
    translate([iw/2 - 0.1, ey - usb_w/2, usb_z0]) cube([wall + 1, usb_w, usb_h]);
    translate([gw/2 - 1.0, ey - 7, usb_z0 - 1.5]) cube([2, 14, usb_h + 3]);
    // USB-C der Ladeplatine (Endwand) mit Mulde
    tx = tp_x0 + c_board + tp[0]/2;
    translate([tx - usb_w/2, -total_l - 1, usb_z0]) cube([usb_w, endw + 2, usb_h]);
    translate([tx - 7, -total_l - 1, usb_z0 - 1.5]) cube([14, 2.2, usb_h + 3]);
    // Schiebeschalter in der Endwand (Hebel schaut heraus)
    translate([sw_x - 3.2, -total_l - 1, back_t + 0.9]) cube([6.4, endw + 2, 2.4]);
    translate([sw_x - 6, -total_l - 1, back_t - 0.1]) cube([12, 2.2, 5]);
  }
}

module griff_deckel() {
  linear_extrude(lid_t) translate([0, -total_l]) rrect(gw, total_l, 4);
  translate([0, 0, lid_t]) linear_extrude(lip_h) difference() {
    translate([-iw/2 + tol, -(total_l - endw) + tol]) square([iw - 2*tol, total_l - endw - top_wall - 2*tol]);
    translate([-iw/2 + tol + 2, -(total_l - endw) + tol + 2]) square([iw - 2*tol - 4, total_l - endw - top_wall - 2*tol - 4]);
  }
}

// ---------- Bauteil-Attrappen (nur Ansicht) ----------

// Bauteil-Attrappen (für die Passungsprüfung und die Ansicht)
module attr_stern() translate([-pn[0]/2, -pn[1]/2, back_t + pad_h]) cube(pn);
module attr_griff() {
  ey = -(top_wall + d_esp + esp_y/2);
  translate([iw/2 - esp[1], ey - esp[0]/2, back_t]) cube([esp[1], esp[0], esp[2]]);
  translate([-bat[0]/2, -(top_wall + d_bat + c_len + bat[1]), back_t]) cube(bat);
  translate([-iw/2 + c_board, -(top_wall + d_tp + c_len + tp[1]), back_t]) cube(tp);
}

if (part == "stern_boden") stern_boden();
else if (part == "attr_stern") attr_stern();
else if (part == "attr_griff") attr_griff();
else if (part == "stern_deckel") stern_deckel();
else if (part == "griff") griff();
else if (part == "griff_deckel") griff_deckel();
else {
  color("#2e7d4f") stern_boden();
  color("#1565c0") attr_stern();
  translate([0, neck_y, 0]) { color("#8b5a2b") griff(); color("#c62828") attr_griff(); }
}
