#!/usr/bin/env python3
"""
printed-rack-nas – parametric generator for a 3D-printed 19" 4U server/NAS case
(mATX board, 2 standing dual-slot GPUs on risers, ATX PSU, 2x 3.5" HDD).
Run it to write nas_case.scad; all parameters are in the P dict below.
Code comments are in German; see README.md for an English overview.

Generator für das 19"-4HE-NAS/Server-Gehäuse (Minisforum BD795M + 2x GTX 1070 + ATX-PSU + 2x HDD).

Quelle der Wahrheit: PARAMETER-Block unten. Das Skript
  1. baut die Geometrie als einfache CSG (Quader, Zylinder, 45°-Keile) in Montagekoordinaten,
  2. schreibt daraus nas_case.scad (OpenSCAD, ein Teil pro "part"-Wert, schon in Druckorientierung),
  3. prüft optional per Voxel: Bauraum (A1 256 mm), Kollisionen Bauteile <-> Gehäuse, und rendert Vorschaubilder.

Koordinaten (Montage): X = Breite von links nach rechts (von vorne gesehen), 0 = linke Außenwand
                       Y = Tiefe, 0 = Außenseite Frontplatte, wächst nach hinten
                       Z = Höhe, 0 = Gehäuseboden (Unterseite)
Aufruf:  python3 nas_case_gen.py            -> schreibt nas_case.scad
         python3 nas_case_gen.py --check    -> zusätzlich Voxel-Checks + Vorschau-PNGs
"""
import math, sys, json

# ============================== PARAMETER ==============================
P = dict(
    # --- Rack / Außenmaße ---
    W        = 434.0,     # Gehäusebreite (Rack-Öffnung 450 minus 2x Ohr-Führung + Spiel)
    D        = 500.0,     # Gesamttiefe inkl. Front- und Rückplatte (500, damit die hinteren Halter druckbar bleiben)
    U4       = 177.8,     # 4 HE
    lip_t    = 0.0,       # (keine Nasen mehr – Gehäuse steht auf dem Rackboden)
    lip_in   = 6.0,       # wie weit die Nasen unter/über das Gehäuse greifen
    lip_gap  = 1.8,       # Luft nach oben innerhalb der 4 HE
    rack_w   = 482.6,     # 19" Gesamtbreite über die Ohren
    rack_open = 450.0,    # lichte Weite zwischen den Rackschienen
    ear_gap  = 0.4,       # Spiel Gehäuse <-> Ohr-Führung (je Seite)
    ear_flange_t = 6.3,   # Dicke der seitlichen Führung (Schublade)
    ear_flange_d = 232.0, # Länge der Führung (endet vor der Wannen-Teilung split_y)
    ear_plate_y = 4.05,   # Ohrplatte sitzt um diese Dicke hinter der Gehäusefront (davor: Sicherungslaschen)
    ear_plate_t = 8.1,    # Dicke der Ohrplatte (trägt das Gehäuse!)
    # Schwalbenschwanz: Feder an der Führung, Nut in der Gehäusewand (45°-Flanken, druckbar ohne Support)
    dt_z = [45.0, 125.0], # Höhen der 2 Federn je Seite
    # Runde Schwalbe (Kopf rund + Hals): Querschnitt Ohr-Hals ~ Gehäuse-Backen (ausgeglichen)
    dt_r = 4.0,           # Radius der Kopf-Rundungen (Kopfbreite = 2*dt_r)
    dt_oval = 6.0,        # Kopf oval: Abstand der beiden Rundungen (Kopfhöhe = 2*dt_r + dt_oval = 14)
    dt_xc = 4.4,          # Mitte Federkopf ab Wandaußenfläche (Kopf liegt in der Wand)
    dt_neck = 9.0,        # Halshöhe (Ohr-seitiger tragender Querschnitt)
    dt_clear = 0.35,      # Spiel Feder/Nut (PETG), rundum
    dt_jaw = 6.0,         # Gehäuse-Backen: Material ober-/unterhalb des Nutkopfs
    dt_back = 2.25,       # Material hinter dem Nutkopf (innen aufgedickter Streifen)
    dt_fillet = 0.8,      # Fase an Halswurzel (Ohr) und Nut-Einlauf (Gehäuse)
    # Hintere Halter am Alu-Rahmenpfosten (T-Nut, M5-Nutsteine), Federn greifen hinten in die Nuten
    rear_slot_y = 700.0,  # Vorderkante 19"-Schiene -> Mitte der hinteren T-Nut (an deinem Rack messen!)
    # Nutfläche hinten liegt auf der Linie der Lochmitten der vorderen 19"-Schiene (gemessen)
    rail_z = (4.0, 172.0),# Höhe der durchgehenden Schiene (oben/unten Platz für Schraubenköpfe)
    rail_joints = [190.0, 370.0, 550.0],  # Stoßstellen (Montage-Y) – 4 Teile je Seite
    tenon_l = 20.0,       # Zapfenlänge am Stoß
    tenon_inset = 15.0,   # Zapfen beginnt so weit unter Ober-/über Unterkante (Gabel-Zinken)
    joint_clear = 0.2,    # Spiel im Zapfen
    key_l = 20.0, key_root = 30.0, key_tip = 50.0,   # Schwalbenschwanz-Schlüssel am Zapfenende (Länge, Höhe Wurzel/Spitze)
    joint_screw_angle = 30.0,      # Schrauben am Stoß schräg von oben/unten (Grad gegen die Senkrechte)
    joint_screw_len = 32.0, m3_pilot = 2.6,
    rh_flange_t = 8.1,    # Anschraubplatte am Profil (liegt an der Nutfläche)
    rh_flange_l = 44.0,   # Länge der Anschraubplatte (in Tiefe)
    rh_adjust = 8.0,      # +- Verstellweg der M5-Langlöcher in der Tiefe
    rh_slot_z = [70.0, 100.0], m5_clear = 5.5, rh_access_d = 10.0,
    rh_z = (22.0, 148.0), # Höhe des Halters
    rh_flare = 1.5,
    strip_limits = {('L', 45.0): (250.0, 11.1), ('R', 125.0): (25.0, 12.0)},   # (bis y, max. Dicke) neben Board / GPU-Leiste
    strip_back_min = 1.0, # Restwand hinter dem abgeflachten Nutdach       # Einlauf-Aufweitung der Nut hinten (fängt die hinteren Federn)
    lock_z = [40.0, 140.0], lock_h = 14.0, lock_w = 7.0,   # Sicherungslaschen an der Front (Schraube von vorne)
    # Griffe vorne (2x), mit M3 von innen in Einschmelzmuttern der Griff-Füße
    # (Griffe sitzen auf den Schrauben der vorderen Wandlaschen: x = wall_tab_cx, z = front_wall_tab_z)
    handle_w = 14.0, handle_foot = 14.0, handle_reach = 35.0, handle_bar = 12.0,
    rack_hole_pitch = 465.1,               # Abstand Rack-Lochmitten horizontal (EIA)
    rack_hole_z = [22.225, 66.675, 111.125, 155.575],# Rackloch-Höhen (EIA, Mittelloch jeder HE) – 4 Schrauben je Ohr
    rack_slot = (10.0, 6.6),               # Langloch Rackohr (Breite x Höhe)

    # --- Wandstärken (Vielfache von 0.45 mm Extrusionsbreite) ---
    wall     = 3.6,       # Seitenwände (8 Perimeter)
    hex_af   = 20.0,      # Waben in Boden/Wänden der Wanne: Schlüsselweite (gegen Warping, spart Material)
    hex_rib  = 4.0,       # Stegbreite zwischen den Waben
    hex_keep = 5.0,       # Mindestabstand Wabe <-> Bohrung/Lasche/Streifen
    hex_seam = 21.0,      # Abstand zu den Teilungsnähten (Nahtleisten 30 breit + Puzzle-Laschen)
    hex_floor = True, hex_walls = True, hex_lid = True, hex_panels = True, hex_rails = True,
    hex_rail_edge = 8.0,  # massiver Rand oben/unten an der Schiene (Biegesteifigkeit)
    floor_t  = 4.05,      # Boden (9)
    front_t  = 4.95,      # Frontplatte (11) – trägt die Rackohren
    rear_t   = 4.05,      # Rückplatte
    lid_t    = 3.15,      # Deckel (7)
    splice_t = 3.6,       # Laschen/Verbinder

    # --- Teilung für den Bambu A1 (256 mm) ---
    split_x  = 217.0,     # Teilung links/rechts (Wanne, Deckel, Front)
    rear_splits = [168.0, 295.0],  # Rückplatte in 3 Teilen (zwischen den Ausschnitten)
    split_y  = 250.0,     # Teilung vorne/hinten
    bed      = 256.0,

    # --- Schrauben / Einschmelzmuttern (M3, z. B. Ruthex M3x5.7) ---
    m3_clear = 3.6,       # Durchgangsloch M3
    ins_d    = 4.0,       # Bohrung Einschmelzmutter M3
    ins_depth= 6.7,       # Einschmelzmutter-Länge + 1
    boss_d   = 9.0,       # Dom-Durchmesser für Einschmelzmutter
    boss_len = 8.0,       # Dom-Länge an Front/Rückplatte
    tab      = 12.0,      # Kantenlänge der Schraublaschen an den Wänden
    tab_t    = 5.0,       # Dicke dieser Laschen

    # --- Mainboard Minisforum BD795M (Micro-ATX 244x244) ---
    mb_w = 244.0, mb_d = 244.0, mb_t = 1.6,
    mb_gap_left = 11.25,  # Abstand Board zur linken Innenwand (Probeeinbau: Löcher 1,75 mm weiter innen + 3,25 mm Luft zur Bodenkante)
    mb_gap_front = 1.0,   # Abstand Board-I/O-Kante zur Innenseite Frontplatte
    standoff_h = 9.5,     # Höhe Abstandshalter über Boden
    # Lochpositionen relativ zur Board-Ecke vorne-links (x entlang I/O-Kante, y nach hinten).
    # Standard: Mini-ITX-Teilmenge C/F/H/J, die jedes mATX-Board hat. BITTE AM BOARD NACHMESSEN!
    mb_holes = [(8.10, 33.02), (165.58, 10.16), (8.10, 165.10), (165.58, 165.10)],   # x +1,75 mm gegen Standard (am BD795M gemessen)
    mb_keepout_h = 65.0,  # Bauteilhöhe über Board (Kühler etc.) für Kollisionscheck
    io_w = 158.75, io_h = 44.45, io_clear = 1.0,
    io_below_board = 3.0, # I/O-Blende beginnt so weit unter Board-Oberkante (wie Vorlage)

    # --- GPU-Schacht (2x GTX 1070, Dual-Slot, stehend, Slotblende vorne) ---
    gpu_slots = 4,          # Slotblenden-Positionen (2 Karten x 2 Slots)
    slot_pitch = 20.32,
    gpu_bay_margin = 20.0,  # Abstand Kartenbereich zur rechten Außenseite
    gpu_slot_top_z = 18.0,  # OBERKANTE des Riser-Slots (Buchse am Boden verschraubt) über Bodenoberseite -> NACHMESSEN!
    tab_above_slot = 106.5, # Slotoberkante -> Auflagefläche Slotblechlasche (Schätzung, +-10 verstellbar)
    gpu_len = 267.0,        # Kartenlänge (1070 FE 267)
    gpu_above_slot = 103.0, # Kartenhöhe über Slotoberkante
    gpu_cable_clear = 28.0, # Platz für PCIe-Stromstecker oben
    ledge_plate_t = 7.2,    # Halteleiste: Platte an der Front (für Einschmelzmuttern)
    ledge_h = 20.0,         # Höhe der Platte
    ledge_shelf_t = 3.0,    # Ablage für die Slotblechlaschen (dünn, Karte sitzt direkt darunter)
    ledge_shelf_d = 12.0,   # Tiefe der Ablage
    ledge_post_w = 10.0,    # Pfosten links/rechts (außerhalb der Karten) mit Einschmelzmutter für Klemmleiste
    clamp_t = 4.0,          # Klemmleiste über den Laschen
    ledge_adjust = 10.0,    # +- Verstellweg über Langlöcher in der Front
    # Riser-Buchsen am Boden: Querschlitze (stufenlos in X) mit Mutternkanal von unten (Mutter steht nicht vor)
    riser_hole_pitch = 118.0,            # Abstand der 2 Langlöcher der Riser-Buchse (Mitte-Mitte)
    riser_center_dy = 86.0,              # Mitte PCIe-Stecker hinter der Slotblech-Innenseite (Schätzung)
    riser_rows = [-10.0, 0.0, 10.0],     # Schlitzreihen je Langloch (+ 10 mm Langloch = +-15 mm Verstellweg)
    riser_plate_l = 140.0,               # Länge Riser-Halteblech (Datenblatt 14 cm)
    riser_spacer_h = 6.0,                # Abstandsleiste unter beiden Riser-Buchsen (Kabel des hinteren läuft unter dem vorderen durch)
    riser_spacer_w = 16.0,               # Breite (deckt nur die mittlere Schlitzreihe ab)
    nut_af = 5.5, nut_h = 2.4,           # M3-Mutter (Schlüsselweite, Höhe)

    # --- Netzteil ATX (150 x 86 x 140-180) hinten links, Lüfter nach unten ---
    psu_x0 = 17.0, psu_w = 150.0, psu_h = 86.0, psu_d = 160.0,
    psu_rail_h = 0.0, psu_lip = 10.0,  # Rand um den Netzteil-Ausschnitt (trägt die 4 ATX-Schrauben)   # Netzteil steht direkt am Boden, Lüfter NACH OBEN (Rack-Gerät darunter)
    psu_guide_h = 10.0, psu_guide_t = 3.6, psu_screw_clear = 4.0,
    # Netzteil-Halterahmen (falls die ATX-Schrauben durch die Rückplatte zu kurz sind)
    psu_post_w = 9.0,     # Rahmen-Pfosten an der Kabelseite, je außen links/rechts (Anschlüsse bleiben mittig frei)
    psu_post_t = 6.0,     # Pfostentiefe (y)
    psu_post_h = 60.0,    # Pfostenhöhe über Boden
    psu_ledge_h = 5.0,    # Halteleiste unten an der Kabelseite
    psu_strap_w = 10.0,   # Bügel über dem Lüfter (Breite in y) – stört den Luftstrom kaum
    psu_strap_t = 6.0,    # Bügelstärke
    psu_strap_post = 13.0,# Bügelpfosten seitlich neben dem Netzteil (Breite in x)
    psu_top_clear = 0.5,
    psu_peg_clear = 0.5,  # Luft Zapfen <-> Wabe in der Seitenwand
    psu_peg_x0 = 0.4,     # Zapfen endet 0,4 mm vor der Außenseite der Wand (dahinter liegt die Schiene)
    # Wanne geteilt in Boden + Seitenwand (beide liegend gedruckt)
    tub_lip_h = 17.0,     # aufstehende Kante (Winkel) des Bodens an der Wand, Höhe über Bodenoberkante
    tub_lip_t = 7.0,      # Dicke der Kante (Einschmelzmutter 5.7 mm passt hinein)
    tub_gap   = 0.15,     # Fuge Wand <-> Boden
    tub_pin_d = 6.0, tub_pin_h = 3.0, tub_pin_clear = 0.2,   # Scherzapfen an der Wand -> Loch in der Kante
    tub_join_n = 6,       # Verbindungspunkte je Wand und Viertel (abwechselnd Zapfen / Schraube)  # Luft zwischen Netzteil-Oberseite und Bügel (1 mm Gummi/Moosgummi unterlegen)

    # --- HDD-Käfig (2x 3.5", flach gestapelt), Anschlüsse zeigen nach vorne ---
    hdd_cx = 358.0, hdd_w = 101.6, hdd_l = 147.0, hdd_h = 26.1,
    hdd_rear_gap = 12.0,     # Luft zwischen HDD-Hinterkante und hinteren Lüftern
    hdd_side_holes = (28.5, 101.6), hdd_side_hole_z = 6.35, hdd_screw_clear = 4.1,  # 6-32 UNC
    hdd_z0 = 10.0, hdd_gap = 8.0, cage_wall = 4.05, cage_base = 4.05,
    # HDD-Käfig von oben bestückbar: Platten mit gedruckten Seitenschienen (6-32 in die Seitenlöcher, Abstand 101,6)
    hdd_hole_span = 101.6,   # Abstand der beiden Seitenlöcher (SFF-8301)
    hdd_rail_t = 6.0,        # Schienendicke (x)
    hdd_rail_cl = 0.4,       # Luft Schiene <-> Käfigwand
    hdd_rail_end = 12.0,     # Schiene steht vor/hinter den Löchern über
    hdd_screw_seat = 2.8,    # Restmaterial unter dem Schraubenkopf -> kurze 6-32 (6 mm) greifen ~3,2 mm, max. 3,56 laut Spezifikation
    hdd_cbore_d = 7.6,       # Senkung für den Kopf (6-32 Flachkopf/Linsenkopf)
    hdd_lip = 4.0,           # Anschlag an den Käfigenden (hält die Schienen in Längsrichtung)

    # --- Lüfter: 2x 120 hinten (Abluft), 1x 92 vorne über der I/O-Blende (Zuluft) ---
    fan_t = 15.0,          # Low-Profile-Lüfter (15 mm)
    fans_rear = [(232.0, 85.0), (358.0, 85.0)], fan120 = 120.0, fan120_hole = 105.0, fan120_cut = 116.0,
    fan92_pos = (90.0, 110.0), fan92 = 92.0, fan92_hole = 82.5, fan92_cut = 88.0,
    io_zone_d = 30.0,
       # Tiefe der I/O-Zone am Board (nur Anschlüsse, max. Höhe = I/O-Blende)
)
FN = 48

# ============================== CSG-Kern ==============================
class Prim:
    """kind: 'box' (x0,y0,z0,x1,y1,z1); 'cyl' (axis, a, b, r, t0, t1) a/b = Koordinaten der
    beiden anderen Achsen; 'wedge' (axis, pts2d, t0, t1) Dreieck in den zwei anderen Achsen."""
    def __init__(self, kind, *a):
        self.kind, self.a = kind, a
def box(x0,y0,z0,x1,y1,z1):
    return Prim('box', min(x0,x1),min(y0,y1),min(z0,z1),max(x0,x1),max(y0,y1),max(z0,z1))
def cyl(axis, a, b, r, t0, t1):
    return Prim('cyl', axis, a, b, r, min(t0,t1), max(t0,t1))
def wedge(axis, pts, t0, t1):
    return Prim('wedge', axis, pts, min(t0,t1), max(t0,t1))
def cone(cx, cy, z0, z1, r0, r1):   # Kegelstumpf (Senkung), Achse z, r0 bei z0, r1 bei z1
    return Prim('cone', cx, cy, z0, z1, r0, r1)
def xcone(cy, cz, x0, x1, r0, r1):   # Kegelstumpf mit Achse x (waagrechte Senkung), r0 bei x0, r1 bei x1
    return Prim('xcone', cy, cz, x0, x1, r0, r1)
def xcsk(cy, cz, face_x, depth, into, r_head=3.1, over=0.5):
    """M3-Senkung an einer Fläche x = face_x; into=+1 geht nach +x, -1 nach -x."""
    rh = P['m3_clear']/2; ro = r_head + (r_head - rh)*over/depth
    if into > 0: return xcone(cy, cz, face_x - over, face_x + depth, ro, rh)
    return xcone(cy, cz, face_x - depth, face_x + over, rh, ro)
def csk(cx, cy, face_z, depth, into, r_head=3.1, over=0.5):
    """M3-Senkung an einer Fläche bei face_z; into=+1 Senkung geht nach +z, -1 nach -z.
    Der Kegel ragt 'over' mm über die Fläche hinaus (gleiche Steigung) -> keine Fast-Doppelpunkte an der Fläche."""
    rh = P['m3_clear']/2; ro = r_head + (r_head - rh)*over/depth
    if into > 0: return cone(cx, cy, face_z - over, face_z + depth, ro, rh)
    return cone(cx, cy, face_z - depth, face_z + over, rh, ro)
def acyl(p0, d, r, L):           # schräger Zylinder: Start p0, Richtung d (Einheitsvektor, dx = 0), Länge L
    return Prim('acyl', tuple(p0), tuple(d), r, L)
def poly(axis, pts, t0, t1):      # konvexes Polygon, extrudiert (gleiche Darstellung wie wedge)
    return Prim('wedge', axis, pts, min(t0,t1), max(t0,t1))

def scad_prim(p):
    if p.kind == 'box':
        x0,y0,z0,x1,y1,z1 = p.a
        return f"translate([{x0:.3f},{y0:.3f},{z0:.3f}]) cube([{x1-x0:.3f},{y1-y0:.3f},{z1-z0:.3f}]);"
    if p.kind == 'cyl':
        ax,a,b,r,t0,t1 = p.a; h = t1-t0
        if ax == 'z': return f"translate([{a:.3f},{b:.3f},{t0:.3f}]) cylinder(h={h:.3f}, r={r:.3f}, $fn={FN});"
        if ax == 'x': return f"translate([{t0:.3f},{a:.3f},{b:.3f}]) rotate([0,90,0]) cylinder(h={h:.3f}, r={r:.3f}, $fn={FN});"
        if ax == 'y': return f"translate([{a:.3f},{t0:.3f},{b:.3f}]) rotate([-90,0,0]) cylinder(h={h:.3f}, r={r:.3f}, $fn={FN});"
    if p.kind == 'wedge':
        ax,pts,t0,t1 = p.a; h = t1-t0
        ps = "[" + ",".join(f"[{u:.3f},{v:.3f}]" for u,v in pts) + "]"
        if ax == 'x':  # Dreieck in (y,z)
            return f"translate([{t0:.3f},0,0]) rotate([90,0,90]) linear_extrude(height={h:.3f}) polygon({ps});"
        if ax == 'y':  # Dreieck in (x,z)
            return f"translate([0,{t1:.3f},0]) rotate([90,0,0]) linear_extrude(height={h:.3f}) polygon({ps});"
        if ax == 'z':  # Dreieck in (x,y)
            return f"translate([0,0,{t0:.3f}]) linear_extrude(height={h:.3f}) polygon({ps});"
    if p.kind == 'cone':
        cx, cy, z0, z1, r0, r1 = p.a
        return f"translate([{cx:.3f},{cy:.3f},{z0:.3f}]) cylinder(h={z1-z0:.3f}, r1={r0:.3f}, r2={r1:.3f}, $fn={FN});"
    if p.kind == 'xcone':
        cy, cz, x0, x1, r0, r1 = p.a
        return f"translate([{x0:.3f},{cy:.3f},{cz:.3f}]) rotate([0,90,0]) cylinder(h={x1-x0:.3f}, r1={r0:.3f}, r2={r1:.3f}, $fn={FN});"
    if p.kind == 'acyl':
        p0, d, r, L = p.a
        assert abs(d[0]) < 1e-9
        th = math.degrees(math.atan2(-d[1], d[2]))
        return f"translate([{p0[0]:.3f},{p0[1]:.3f},{p0[2]:.3f}]) rotate([{th:.3f},0,0]) cylinder(h={L:.3f}, r={r:.3f}, $fn={FN});"
    raise ValueError(p.kind)

def prim_bbox(p):
    if p.kind == 'xcone':
        cy, cz, x0, x1, r0, r1 = p.a; r = max(r0, r1)
        return (x0, cy - r, cz - r, x1, cy + r, cz + r)
    if p.kind == 'cone':
        cx, cy, z0, z1, r0, r1 = p.a; r = max(r0, r1)
        return (cx - r, cy - r, z0, cx + r, cy + r, z1)
    if p.kind == 'acyl':
        p0, d, r, L = p.a; p1 = [p0[i] + d[i]*L for i in range(3)]
        return (min(p0[0], p1[0]) - r, min(p0[1], p1[1]) - r, min(p0[2], p1[2]) - r, max(p0[0], p1[0]) + r, max(p0[1], p1[1]) + r, max(p0[2], p1[2]) + r)
    if p.kind == 'box': return p.a
    if p.kind == 'cyl':
        ax,a,b,r,t0,t1 = p.a
        if ax=='z': return (a-r,b-r,t0,a+r,b+r,t1)
        if ax=='x': return (t0,a-r,b-r,t1,a+r,b+r)
        if ax=='y': return (a-r,t0,b-r,a+r,t1,b+r)
    if p.kind == 'wedge':
        ax,pts,t0,t1 = p.a; us=[q[0] for q in pts]; vs=[q[1] for q in pts]
        if ax=='x': return (t0,min(us),min(vs),t1,max(us),max(vs))
        if ax=='y': return (min(us),t0,min(vs),max(us),t1,max(vs))
        if ax=='z': return (min(us),min(vs),t0,max(us),max(vs),t1)

class Part:
    def __init__(self, name, desc, printed=True):
        self.name, self.desc, self.printed = name, desc, printed
        self.add, self.sub = [], []
        self.print_rot = None     # 'front' | 'rear' | 'xflat' | None
        self.count = 1
    def bbox(self):
        bb = [prim_bbox(p) for p in self.add]
        return (min(b[0] for b in bb), min(b[1] for b in bb), min(b[2] for b in bb),
                max(b[3] for b in bb), max(b[4] for b in bb), max(b[5] for b in bb))

# ============================== Abgeleitete Werte ==============================
P['H'] = round(P['U4'] - 2*P['lip_t'] - P['lip_gap'], 2)   # Gehäusehöhe zwischen den Nasen
W,D,H = P['W'],P['D'],P['H']
wall, fl, ft, rt, lt = P['wall'],P['floor_t'],P['front_t'],P['rear_t'],P['lid_t']
Hw = H - lt                         # Höhe von Wänden/Platten (Deckel liegt oben drauf)
xi0, xi1 = wall, W - wall           # Innenwände
yi0, yi1 = ft, D - rt               # Innenseite Front / Rück
zf = fl                             # Bodenoberseite
sx, sy = P['split_x'], P['split_y']
lsy = 246.0   # Deckel-Teilung (vorne 246 + Puzzle-Lasche 8 = 254 <= 256)
ear_w = (P['rack_w'] - W)/2
P['rear_slot_face'] = P['rack_hole_pitch']/2 - W/2   # Nutfläche hinten = Linie der vorderen Rack-Lochmitten
P['gpu_bay_x1'] = W - P['gpu_bay_margin']
flange_x = (-P['ear_gap'] - P['ear_flange_t'], -P['ear_gap'])
assert flange_x[0] > W/2 - P['rack_open']/2, 'Ohr-Führung kollidiert mit der Rackschiene'
fz = 0.01

mbx0 = xi0 + P['mb_gap_left']; mby0 = yi0 + P['mb_gap_front']
mbz0 = zf + P['standoff_h']         # Board-Unterseite
mb_top = mbz0 + P['mb_t']
io_x0, io_x1 = mbx0 - P['io_clear'], mbx0 + P['io_w'] + P['io_clear']   # I/O-Öffnung wandert mit dem Board
io_z0 = mb_top - P['io_below_board'] - P['io_clear']; io_z1 = io_z0 + P['io_h'] + 2*P['io_clear']

# GPU
pitch = P['slot_pitch']; n_sl = P['gpu_slots']
gpu_open_x1 = P['gpu_bay_x1'] - 4.0
gpu_open_x0 = gpu_open_x1 - (n_sl*pitch - 1.4)
gpu_cx = (gpu_open_x0 + gpu_open_x1)/2
slot_cx = [gpu_cx + (i - (n_sl-1)/2)*pitch for i in range(n_sl)]
slot_top = zf + P['gpu_slot_top_z']
z_tab = slot_top + P['tab_above_slot']                 # Oberseite Ablage = Auflage der Laschen
ledge_x0 = gpu_open_x0 - 14; ledge_x1 = gpu_open_x1 + 11.5
ledge_screw_x = [ledge_x0 + 8.0, ledge_x1 - 8.0]   # weiter innen, damit der Griff den Schraubendreher nicht behindert
ledge_screw_z = z_tab - P['ledge_h']/2
gpu_open_z0 = slot_top - 8.0
gpu_open_z1 = z_tab - P['ledge_h'] - P['ledge_adjust'] - 2.0
card_y0 = yi0 + P['ledge_plate_t'] + 0.5
card_top = slot_top + P['gpu_above_slot']

# PSU
psu_x0 = P['psu_x0']; psu_x1 = psu_x0 + P['psu_w']
psu_z0 = zf + P['psu_rail_h']; psu_z1 = psu_z0 + P['psu_h']
psu_y1 = yi1; psu_y0 = psu_y1 - P['psu_d']
psu_strap_y = (psu_y0 + psu_y1)/2; psu_strap_z = psu_z1 + P['psu_top_clear']
psu_sp_x = ((xi0, psu_x0 - 0.5 - P['psu_guide_t'] - 0.3), (psu_x1 + 0.5, psu_x1 + 0.5 + P['psu_strap_post']))   # Bügelpfosten links (an der Wand) / rechts

# HDD
hw, hl, hh = P['hdd_w'], P['hdd_l'], P['hdd_h']
hdd_x0 = P['hdd_cx'] - hw/2; hdd_x1 = P['hdd_cx'] + hw/2
hdd_y1 = D - rt - P['fan_t'] - P['hdd_rear_gap']; hdd_y0 = hdd_y1 - hl
hdd_z = [zf + P['hdd_z0'] - zf + 0, 0]
# Befestigung des Käfigs am Boden bleibt wie beim ersten Käfig (Boden ist schon so gedruckt) -> fest eingefroren
_old_cx0 = P['hdd_cx'] - hw/2 - 0.3 - P['cage_wall']; _old_cx1 = P['hdd_cx'] + hw/2 + 0.3 + P['cage_wall']
_old_hy = [hdd_y1 - P['hdd_side_holes'][0], hdd_y1 - P['hdd_side_holes'][1]]
CAGE_FLOOR_Y = (min(_old_hy) - 12, max(_old_hy) + 14)                     # alte Käfiglänge (für Bodenkante-Aussparung)
CAGE_FLOOR_HOLES = [(cx, cy) for cx in (_old_cx0 - 6, _old_cx1 + 6) for cy in (CAGE_FLOOR_Y[0] + 10, CAGE_FLOOR_Y[1] - 10)]
# neuer Käfig: Platten mit Schienen, von oben eingesetzt, unten auf dem Käfigboden, die zweite auf den Schienen der ersten
hdd_rail_h = hh + P['hdd_gap']
hdd_z0a = P['cage_base']; hdd_z0b = hdd_z0a + hdd_rail_h
cw = P['cage_wall']
cage_in_x0 = P['hdd_cx'] - hw/2 - P['hdd_rail_t'] - P['hdd_rail_cl']; cage_in_x1 = 2*P['hdd_cx'] - cage_in_x0
cage_x0 = cage_in_x0 - cw; cage_x1 = cage_in_x1 + cw
hdd_yc = (hdd_y0 + hdd_y1)/2
hdd_rail_l = P['hdd_hole_span'] + 2*P['hdd_rail_end']
cage_y0 = hdd_yc - hdd_rail_l/2 - 0.3 - P['hdd_lip']; cage_y1 = 2*hdd_yc - cage_y0
cage_top = zf + P['cage_base'] + 2*hdd_rail_h
hole_y = [hdd_yc - P['hdd_hole_span']/2, hdd_yc + P['hdd_hole_span']/2]
CAGE_R_NOTCH = (P['dt_z'][0] - 13.35 - 1.0, P['dt_z'][0] + 13.35 + 1.0)   # z-Bereich des unteren Nutstreifens rechts (+1 mm Luft)

# Fans
fan_y0 = yi1 - P['fan_t']

# Befestigungspunkte
tabv = P['tab']; tabt = P['tab_t']; bl = P['boss_len']; bd = P['boss_d']
panel_tab_t = 8.0   # Laschen liegen direkt an Front/Rück an, Einschmelzmutter von der Plattenseite (Schraube von außen)
front_tab_y = (yi0 - fz, yi0 + panel_tab_t)
rear_tab_y  = (yi1 - panel_tab_t, yi1 + fz)
wall_tab_cx = {'L': xi0 + tabv/2, 'R': xi1 - tabv/2}
front_wall_tab_z = {'L': [90.0, 160.0], 'R': [90.0, 160.0]}
rear_wall_tab_z  = {'L': [90.0, 160.0], 'R': [90.0, 160.0]}
floor_tab_cz = zf + 1.0 + bd/2
front_floor_tab_x = [300.0, W - 14.0]
rear_floor_tab_x  = [232.0, 358.0]   # unter den Lüftern
lid_tab_y = [40.0, 150.0, 340.0, 460.0]

# Verbinder (Laschen) – Positionen
bar_W, bar_hole_off_W, bar_pitch, bar_t = 30.0, 9.0, 40.0, 3.6
# Durchgehende Nahtleisten mit Mittelrippe (T-Profil) + Kreuzstück an der Nahtkreuzung + Mittelsäule.
# (Name, Ebene 'floor'/'lid', Richtung: 'y' = Leiste auf der Naht x=split_x, 'x' = auf der Quernaht, von, bis, Rippenhöhe)
SEAM_BARS = [
    ('bar_f_x1', 'floor', 'y', 10.0, 195.0, 5.0),    # unter dem Board -> niedrige Rippe
    ('bar_f_x2', 'floor', 'y', 305.0, 480.0, 12.0),
    ('bar_f_y1', 'floor', 'x', 10.0, 162.0, 5.0),    # Board-Kante
    ('bar_f_y2', 'floor', 'x', 272.0, 420.0, 5.0),   # unter den GPUs
    ('bar_l_x1', 'lid', 'y', 10.0, 191.0, 12.0),
    ('bar_l_x2', 'lid', 'y', 301.0, 490.0, 12.0),
    ('bar_l_y1', 'lid', 'x', 10.0, 162.0, 12.0),
    ('bar_l_y2', 'lid', 'x', 272.0, 424.0, 12.0),
]
CROSS_ARM = 50.0
col_xy = (sx, 270.0); col_w = 24.0      # Mittelsäule (Boden <-> Deckel), hinter der Board-Kante
def seam_of(level, d):  return sx if d == 'y' else (sy if level == 'floor' else lsy)
PZ_POS = {('floor', 'y'): [95.0, 205.0, 290.0, 375.0, 465.0], ('floor', 'x'): [110.0, 330.0, 415.0],
          ('lid', 'y'): [115.0, 230.0, 270.0, 385.0, 485.0], ('lid', 'x'): [110.0, 330.0, 400.0]}
def bar_holes(level, d, a, b):
    """Loch-Mittelpunkte (Montage x,y) einer Leiste; nicht auf Puzzle-Laschen und nicht an der Säule."""
    s_ = seam_of(level, d); out = []
    tabs = PZ_POS[(level, d)]
    ok = lambda u: all(abs(u - t) >= 12 for t in tabs)
    us = []; u = a + 10
    while u <= b - 10:                       # ca. alle bar_pitch mm, Puzzle-Laschen auslassen
        if ok(u) and (not us or u - us[-1] >= bar_pitch - 10): us.append(u); u += bar_pitch - 10; continue
        u += 2
    if us and b - 10 - us[-1] > 20 and ok(b - 10): us.append(b - 10)
    for u in us:
        for off in (-bar_hole_off_W, bar_hole_off_W):
            out.append((s_ + off, u) if d == 'y' else (u, s_ + off))
    return out
def cross_holes(level):
    cxy = (sx, sy if level == 'floor' else lsy); out = []
    for t in (-45.0, -25.0, 25.0, 45.0):
        for off in (-bar_hole_off_W, bar_hole_off_W):
            p1 = (cxy[0] + off, cxy[1] + t); p2 = (cxy[0] + t, cxy[1] + off)
            for p in (p1, p2):
                if abs(p[0] - col_xy[0]) < col_w/2 + 4 and abs(p[1] - col_xy[1]) < col_w/2 + 4: continue
                out.append(p)
    return out
def col_screws():
    return [(col_xy[0] + dx, col_xy[1] + dy) for dx in (-6, 6) for dy in (-6, 6)]
wall_plate_z = (61.0, 102.0); wall_plate_w = 30.0   # zwischen den Nut-Streifen
panel_bar_hole_dx = 13.0
def panel_bar_list(is_front):
    if is_front: return [(sx, 95.0), (sx, 145.0)]
    return [(P['rear_splits'][0], 158.0), (P['rear_splits'][1], 158.0), (P['rear_splits'][1], 15.0)]

def riser_center_y():
    return card_y0 + P['riser_center_dy']
def riser_slot_rows():
    yc = riser_center_y()
    return [yc + sgn*P['riser_hole_pitch']/2 + d for sgn in (-1, 1) for d in P['riser_rows']]
CLIP_X = (-200.0, 700.0)   # X-Bereich der Clip-Polygone (deckt das ganze Gehäuse samt Schienen ab)
def lock_x(side):
    c = (flange_x[0] + flange_x[1])/2
    return c if side == 'L' else W - c
# Runde Schwalbe (Profil in x/z, Achse y). x = 0 ist die Wandaußenfläche (links), rechts gespiegelt.
groove_r = P['dt_r'] + P['dt_clear']
groove_depth = P['dt_xc'] + groove_r                                # tiefster Punkt der Nut ab Außenfläche
strip_half = groove_r + P['dt_oval']/2 + P['dt_jaw']                                   # halbe Höhe des Innenstreifens
def _mir(side, prims):
    if side == 'L': return prims
    out = []
    for p in prims:
        if p.kind == 'box':
            x0, y0, z0, x1, y1, z1 = p.a; out.append(box(W - x1, y0, z0, W - x0, y1, z1))
        elif p.kind == 'cyl':
            ax, a, b, r, t0, t1 = p.a
            if ax == 'x': out.append(cyl('x', a, b, r, W - t1, W - t0))
            elif ax == 'y': out.append(cyl('y', W - a, b, r, t0, t1))
            else: out.append(cyl('z', W - a, b, r, t0, t1))
        elif p.kind == 'acyl':
            p0, d, r, L = p.a; out.append(acyl((W - p0[0], p0[1], p0[2]), d, r, L))
        elif p.kind == 'cone':
            cx, cy, z0, z1, r0, r1 = p.a; out.append(cone(W - cx, cy, z0, z1, r0, r1))
        elif p.kind == 'xcone':
            cy, cz, x0, x1, r0, r1 = p.a; out.append(xcone(cy, cz, W - x1, W - x0, r1, r0))
        else:
            ax, pts, t0, t1 = p.a; out.append(poly(ax, [(W - x, z) for x, z in pts][::-1], t0, t1))
    return out
def _oval(xc, cz, r, y0, y1):
    e = P['dt_oval']/2
    return [cyl('y', xc, cz - e, r, y0, y1), cyl('y', xc, cz + e, r, y0, y1), box(xc - r, y0, cz - e, xc + r, y1, cz + e)]
def groove_apex(extra=0.0):
    """Tiefe (ab Außenfläche) der Spitze des 45°-Dachs über dem Nutkopf (liegend gedruckte Wand)."""
    r = groove_r + extra; kk = 0.95*r*math.sqrt(0.5)
    return P['dt_xc'] + kk + P['dt_oval']/2 + kk
def groove_prims(side, cz, y0, y1, extra=0.0, roof='z', x_max=None):
    """Nut: ovaler Kopf + Halsschlitz + Einlauffasen. roof='z': Tropfen-Dach nach oben (stehend gedruckt,
    Rückplatte); roof='x': 45°-Dach in die Tiefe (Wand liegt beim Druck auf der Außenseite) -> ohne Stützen.
    x_max: Dach dort flach abschneiden (Einlauf-Aufweitung)."""
    xc, r = P['dt_xc'], groove_r + extra; hn = P['dt_neck']/2 + P['dt_clear'] + extra; f = P['dt_fillet']
    k = r*math.sqrt(0.5); e = P['dt_oval']/2; zt = cz + e
    pr = _oval(xc, cz, r, y0, y1)
    kk = 0.95*k   # Ecken leicht innerhalb des Kreises -> keine zusammenfallenden Punkte mit dem Zylinder-Polygon
    if roof == 'z':
        pr.append(poly('y', [(xc, zt), (xc + kk, zt + kk), (xc, zt + r*math.sqrt(2)), (xc - kk, zt + kk)], y0, y1))   # Tropfen-Dach
    else:
        ax = xc + kk + e + kk                                           # Dachspitze (45° zu beiden Seiten)
        if x_max is not None and ax > x_max:
            d = ax - x_max
            pts = [(xc, cz - e - r*0.95), (xc + kk, cz - e - kk), (x_max, cz - d), (x_max, cz + d), (xc + kk, cz + e + kk), (xc, cz + e + r*0.95)]
        else:
            pts = [(xc, cz - e - r*0.95), (xc + kk, cz - e - kk), (ax, cz), (xc + kk, cz + e + kk), (xc, cz + e + r*0.95)]
        pr.append(poly('y', pts, y0, y1))
    pr.append(box(-fz, y0, cz - hn, xc, y1, cz + hn))
    pr.append(poly('y', [(-fz, cz + hn - fz), (-fz, cz + hn + f), (f, cz + hn - fz)], y0, y1))   # Einlauf oben
    pr.append(poly('y', [(-fz, cz - hn + fz), (f, cz - hn + fz), (-fz, cz - hn - f)], y0, y1))   # Einlauf unten
    return _mir(side, pr)
strip_xs = groove_apex() + P['dt_back']        # Innenkante der Nut-Streifen an der (liegend gedruckten) Wand
def strip_segments(side, cz):
    """(y0, y1, xs) je Nut-Streifen: voll dick, außer wo Board (links unten vorne) bzw. GPU-Halteleiste
    (rechts oben vorne) im Weg sind -> dort dünner, das 45°-Dach endet in einer kurzen flachen Brücke."""
    lim = P['strip_limits'].get((side, cz))
    if not lim: return [(yi0, yi1, strip_xs)]
    yb, xs = lim
    return [(yi0, yb + 1.0, xs), (yb + 0.5, yi1, strip_xs)]
def tongue_prims(side, cz, y0, y1):
    """Feder am Ohr: Hals ab Führung + ovaler Kopf + Fasen an der Halswurzel."""
    xc, r = P['dt_xc'], P['dt_r']; hn = P['dt_neck']/2; f = P['dt_fillet']; x0 = flange_x[1] - fz
    pr = [box(x0, y0, cz - hn, xc, y1, cz + hn)] + _oval(xc, cz, r, y0, y1)
    pr += [poly('y', [(x0, cz + hn - fz), (x0 + f, cz + hn - fz), (x0, cz + hn + f)], y0, y1),
           poly('y', [(x0, cz - hn + fz), (x0, cz - hn - f), (x0 + f, cz - hn + fz)], y0, y1)]
    return _mir(side, pr)

def tab_insert(cx, cz, ys):
    """Einschmelzmutter in einer Lasche, von der Front-/Rückplatten-Seite her (Schraube kommt von außen)."""
    if ys[0] < D/2: return cyl('y', cx, cz, P['ins_d']/2, ys[0] - fz, yi0 + P['ins_depth'])
    return cyl('y', cx, cz, P['ins_d']/2, yi1 - P['ins_depth'], ys[1] + fz)

M4_CLEAR, M4_NUT_AF, M4_NUT_H = 4.6, 7.0, 3.2
PB_IN_T, PB_OUT_T = 6.3, 3.6        # Nahtlasche innen (mit eingelassener Mutter) / außen
# ============================== Bauteile (Gehäuse) ==============================
def tub_full():
    """Boden + Seitenwände (vor dem Aufteilen) mit allen Anbauten und Löchern."""
    add, sub = [], []
    add.append(box(0, yi0, 0, W, yi1, fl))                       # Boden
    add.append(box(0, yi0, 0, wall, yi1, Hw))                    # linke Wand
    add.append(box(W-wall, yi0, 0, W, yi1, Hw))                  # rechte Wand
    # Board-Abstandshalter mit Einschmelzmuttern
    for hx, hy in P['mb_holes']:
        cx, cy = mbx0 + hx, mby0 + hy
        add.append(cyl('z', cx, cy, bd/2, zf - fz, mbz0))
        sub.append(cyl('z', cx, cy, P['ins_d']/2, mbz0 - P['ins_depth'], mbz0 + fz))
    # Wandlaschen vorne/hinten (Schraube M3 von innen in Einschmelzmutter der Platte)
    for side in 'LR':
        x0, x1 = (xi0 - fz, xi0 + tabv) if side == 'L' else (xi1 - tabv, xi1 + fz)   # leicht in die Wand -> keine berührenden Flächen
        for ys, zs in ((front_tab_y, front_wall_tab_z[side]), (rear_tab_y, rear_wall_tab_z[side])):
            for cz in zs:
                # Lasche + 45°-Stütze darunter als EIN Körper (keine berührenden Flächen)
                zb, zt_ = cz - tabv/2, cz + tabv/2
                if side == 'L': pts = [(xi0 - fz, zb - tabv), (xi0 + tabv, zb), (xi0 + tabv, zt_), (xi0 - fz, zt_)]
                else:           pts = [(xi1 + fz, zb - tabv), (xi1 + fz, zt_), (xi1 - tabv, zt_), (xi1 - tabv, zb)]
                add.append(poly('y', pts, ys[0], ys[1]))
                sub.append(tab_insert(wall_tab_cx[side], cz, ys))
        # Deckellaschen oben (Einschmelzmutter senkrecht)
        for cy in lid_tab_y:
            zb = Hw - tabv
            if side == 'L': pts = [(xi0 - fz, zb - tabv), (xi0 + tabv, zb), (xi0 + tabv, Hw), (xi0 - fz, Hw)]
            else:           pts = [(xi1 + fz, zb - tabv), (xi1 + fz, Hw), (xi1 - tabv, Hw), (xi1 - tabv, zb)]
            add.append(poly('y', pts, cy - tabv/2, cy + tabv/2))
            sub.append(cyl('z', wall_tab_cx[side], cy, P['ins_d']/2, Hw - P['ins_depth'], Hw + fz))
    # Schwalbenschwanz-Nuten (außen) + innen aufgedickte Streifen, über die ganze Länge, hinten offen
    for side in 'LR':
        for cz in P['dt_z']:
            zs0, zs1 = cz - strip_half, cz + strip_half
            for (ya, yb, xs) in strip_segments(side, cz):   # Wand liegend gedruckt -> Streifen ohne 45°-Unterseite
                if side == 'L': add.append(box(xi0 - fz, ya, zs0, xs, yb, zs1))
                else:           add.append(box(W - xs, ya, zs0, xi1 + fz, yb, zs1))
                xm = xs - P['strip_back_min'] if xs < strip_xs - 0.01 else None
                sub.extend(groove_prims(side, cz, max(ya - 0.5, yi0 + 1.0), yb + (0.5 if yb < yi1 else D + 1 - yi1), roof='x', x_max=xm))
            sub.extend(groove_prims(side, cz, D - 15.0, D + 1, extra=P['rh_flare'], roof='x', x_max=strip_xs - 1.2))   # Einlauf hinten
    # Bodenlaschen vorne/hinten
    for xs, ys in ((front_floor_tab_x, front_tab_y), (rear_floor_tab_x, rear_tab_y)):
        for cx in xs:
            add.append(box(cx - tabv/2, ys[0], zf - fz, cx + tabv/2, ys[1], floor_tab_cz + tabv/2 - 1))
            sub.append(tab_insert(cx, floor_tab_cz, ys))
    # Löcher für Nahtleisten, Kreuzstück und Säule: M3 von unten, Senkkopf im Boden (nichts steht vor)
    pts = [h for (nm, lv, d, a, b, rib) in SEAM_BARS if lv == 'floor' for h in bar_holes(lv, d, a, b)]
    pts += cross_holes('floor') + col_screws()
    for (hx, hy) in pts:
        sub.append(cyl('z', hx, hy, P['m3_clear']/2, -fz, fl + fz))
        sub.append(csk(hx, hy, 0.0, 1.7, +1))
    # Löcher für Wand-Verbindungsplatten (Naht y=split_y)
    for xw0, xw1 in ((-fz, wall + fz), (W - wall - fz, W + fz)):
        for dy in (-bar_hole_off_W, bar_hole_off_W):
            for zz in (wall_plate_z[0] + 8, wall_plate_z[1] - 8):
                sub.append(cyl('x', sy + dy, zz, P['m3_clear']/2, xw0, xw1))
                # gestufte Senkung außen (Senkkopf darf nicht in die Schiene ragen)
                for dep, rr in ((0.6, 3.1), (1.2, 2.6), (1.7, 2.1)):
                    if xw0 < 1: sub.append(cyl('x', sy + dy, zz, rr, -fz, dep))
                    else:       sub.append(cyl('x', sy + dy, zz, rr, W - dep, W + fz))
    # GPU-Schacht: Querschlitze für die 2 Riser-Buchsen (M3 von oben durch das Langloch der Buchse,
    # Mutter von unten im T-Kanal -> nichts steht unter dem Boden vor, Gehäuse gleitet auf dem Rackboden)
    sx0, sx1 = gpu_open_x0 - 6, gpu_open_x1 + 2
    ch_w = P['nut_af'] + 0.6; ch_h = P['nut_h'] + 0.3
    for y in riser_slot_rows():
        sub.append(box(sx0, y - P['m3_clear']/2, -fz, sx1, y + P['m3_clear']/2, fl + fz))
        sub.append(box(sx0 - 4, y - ch_w/2, -fz, sx1 + 4, y + ch_w/2, ch_h))
    # Netzteil: seitliche Führungen am Boden (Lüfter oben, saugt Luft aus dem Gehäuse) + Langlöcher für Klemme
    gt, gh = P['psu_guide_t'], P['psu_guide_h']
    add.append(box(psu_x0 - 0.5 - gt, psu_y0 + 10, zf - fz, psu_x0 - 0.5, psu_y1 - 4, zf + gh))
    add.append(box(psu_x1 + 0.5, psu_y0 + 10, zf - fz, psu_x1 + 0.5 + gt, psu_y1 - 4, zf + gh))
    # Halterahmen an der Kabelseite: 2 Pfosten außen + niedrige Leiste unten, 45°-Stützen nach vorne
    pw, pt_, ph = P['psu_post_w'], P['psu_post_t'], P['psu_post_h']
    yb1 = psu_y0 - 0.5; yb0 = yb1 - pt_
    for x0, x1 in ((psu_x0, psu_x0 + pw), (psu_x1 - pw, psu_x1)):
        add.append(box(x0, yb0, zf - fz, x1, yb1, zf + ph))
        add.append(wedge('x', [(yb0 + fz, zf - fz), (yb0 - 14, zf - fz), (yb0 + fz, zf + 14)], x0, x1))
    add.append(box(psu_x0 + pw - fz, yb0, zf - fz, psu_x1 - pw + fz, yb1, zf + P['psu_ledge_h']))
    # Bügelpfosten links/rechts neben dem Netzteil (Mitte der Tiefe), oben Einschmelzmutter M3
    sw = P['psu_strap_w'] + 2
    for i, (x0, x1) in enumerate(psu_sp_x):
        if i == 0:   # linker Pfosten hängt an der Seitenwand (eigenes Druckteil) -> steht knapp über dem Boden
            add.append(box(x0 - fz, psu_strap_y - sw/2, zf + 0.2, x1, psu_strap_y + sw/2, psu_strap_z))
        else:
            add.append(box(x0, psu_strap_y - sw/2, zf - fz, x1, psu_strap_y + sw/2, psu_strap_z))
        if i == 1:   # freistehender Pfosten: 45°-Stütze nach außen
            add.append(wedge('y', [(x1 - fz, zf - fz), (x1 + 16, zf - fz), (x1 - fz, zf + 16)], psu_strap_y - sw/2, psu_strap_y + sw/2))
        sub.append(cyl('z', (x0 + x1)/2, psu_strap_y, P['ins_d']/2, psu_strap_z - P['ins_depth'], psu_strap_z + fz))
    # Fuge Boden <-> Seitenwand: Kante am Boden, Scherzapfen an der Wand, M3 von außen in Einschmelzmutter
    add_j, sub_j = tub_joint()
    add.extend(add_j); sub.extend(sub_j)
    # HDD-Käfig: 4 Befestigungslöcher (Lage fest, unabhängig vom Käfig-Design)
    for cx, cy in CAGE_FLOOR_HOLES:
        if True:
            sub.append(cyl('z', cx, cy, P['m3_clear']/2, -fz, fl + fz))
            sub.append(csk(cx, cy, 0.0, 1.7, +1))     # Senkkopf von unten

    return add, sub

def tub_joint_spans(side):
    """y-Abschnitte der Bodenkante je Seite (unterbrochen an Naht, Netzteil-Pfosten links, HDD-Käfig rechts)."""
    cuts = [(sy - 16.0, sy + 16.0)]
    if side == 'L': cuts.append((psu_strap_y - (P['psu_strap_w'] + 2)/2 - 1.0, psu_strap_y + (P['psu_strap_w'] + 2)/2 + 1.0))
    else:           cuts.append((CAGE_FLOOR_Y[0] - 1.5, CAGE_FLOOR_Y[1] + 1.5))
    spans, y = [], yi0
    for a, b in sorted(cuts):
        if a > y: spans.append((y, a))
        y = max(y, b)
    if y < yi1: spans.append((y, yi1))
    return spans

def tub_joint_points(side):
    """Verbindungspunkte (y, 'pin'|'screw') je Seite, je Viertel gleichmäßig, nur auf der Kante."""
    pts = []
    for qa, qb in ((yi0, sy), (sy, yi1)):
        n = P['tub_join_n']; a, b = qa + 16.0, qb - 16.0
        for i in range(n):
            y = a + (b - a)*(i + 0.5)/n
            if any(s0 + 8 <= y <= s1 - 8 for s0, s1 in tub_joint_spans(side)):
                pts.append((y, 'pin' if i % 2 == 0 else 'screw'))
    return pts

def tub_joint():
    add, sub = [], []
    g, lt, lh = P['tub_gap'], P['tub_lip_t'], P['tub_lip_h']
    zc = fl + lh/2
    for side in 'LR':
        xin = xi0 + g if side == 'L' else xi1 - g            # Fugenfläche der Kante (= Schnittebene des Bodens)
        xa, xb = (xin - 0.5, xin + lt) if side == 'L' else (xin - lt, xin + 0.5)   # ragt über die Schnittebene -> sauberer Schnitt
        for y0, y1 in tub_joint_spans(side):
            q = box(xa, y0, fl - fz, xb, y1, fl + lh); q.floor_owned = True; add.append(q)
        sgn = 1 if side == 'L' else -1
        for y, kind in tub_joint_points(side):
            if kind == 'pin':
                pd, ph = P['tub_pin_d'], P['tub_pin_h']
                wf = xi0 if side == 'L' else xi1
                add.append(cyl('x', y, zc, pd/2, wf - sgn*fz, wf + sgn*(g + ph)))           # Zapfen an der Wand
                hd = pd + P['tub_pin_clear']*2
                q = cyl('x', y, zc, hd/2, xin - sgn*1.0, xin + sgn*(ph + 0.5)); q.floor_only = True; sub.append(q)   # Loch in der Kante (nur Boden)
            else:
                ox = 0.0 if side == 'L' else W                                              # Außenfläche
                sub.append(cyl('x', y, zc, P['m3_clear']/2, ox - sgn*fz, xin + sgn*fz))    # durch die Wand
                sub.append(xcsk(y, zc, ox, 1.7, sgn))                                       # Senkkopf außen (unter der Schiene bündig)
                sub.append(cyl('x', y, zc, P['ins_d']/2, xin - sgn*1.0, xin + sgn*P['ins_depth']))   # Einschmelzmutter in der Kante
    return add, sub

def panel_common(is_front):
    add, sub = [], []
    if is_front:
        y0, y1 = 0.0, ft
        add.append(box(0, y0, 0, W, y1, Hw))
        yb0, yb1 = ft - fz, ft + bl
        tabs_z = front_wall_tab_z; fxs = front_floor_tab_x
    else:
        y0, y1 = D - rt, D
        add.append(box(0, y0, 0, W, y1, Hw))
        yb0, yb1 = D - rt - bl, D - rt + fz
        tabs_z = rear_wall_tab_z; fxs = rear_floor_tab_x
    # Durchgangslöcher für die Schrauben von außen in die Wand- und Bodenlaschen
    for side in 'LR':
        for cz in tabs_z[side]: sub.append(cyl('y', wall_tab_cx[side], cz, P['m3_clear']/2, y0 - fz, y1 + fz))
    for cx in fxs: sub.append(cyl('y', cx, floor_tab_cz, P['m3_clear']/2, y0 - fz, y1 + fz))
    def boss(cx, cz):
        add.append(cyl('y', cx, cz, bd/2, yb0, yb1))
        if is_front: sub.append(cyl('y', cx, cz, P['ins_d']/2, yb1 - P['ins_depth'], yb1 + fz))
        else:        sub.append(cyl('y', cx, cz, P['ins_d']/2, yb0 - fz, yb0 + P['ins_depth']))
    # Nahtlaschen beidseitig (innen + außen), durchgeschraubt: M3-Schraube außen, Mutter innen
    for seam, cz in panel_bar_list(is_front):
        for dx in (-panel_bar_hole_dx, panel_bar_hole_dx):
            sub.append(cyl('y', seam + dx, cz, M4_CLEAR/2, y0 - fz, y1 + fz))
    return add, sub, (y0, y1)

def front_full():
    add, sub, (y0, y1) = panel_common(True)
    c = lambda: (y0 - fz, y1 + fz)
    a, b = c()
    # Sicherungslaschen seitlich: liegen vor der Ohrplatte, M3 von vorne in Einschmelzmutter im Ohr
    for xl0, xl1, xh in ((-P['lock_w'], fz, lock_x('L')), (W - fz, W + P['lock_w'], lock_x('R'))):
        for cz in P['lock_z']:
            add.append(box(xl0, 0, cz - P['lock_h']/2, xl1, P['ear_plate_y'], cz + P['lock_h']/2))
            sub.append(cyl('y', xh, cz, P['m3_clear']/2, -fz, P['ear_plate_y'] + fz))
    # 92er-Lüfter (Zuluft) über der I/O-Blende
    fx, fzc = P['fan92_pos']
    sub.append(cyl('y', fx, fzc, P['fan92_cut']/2, a, b))
    for dx in (-P['fan92_hole']/2, P['fan92_hole']/2):
        for dz in (-P['fan92_hole']/2, P['fan92_hole']/2):
            sub.append(cyl('y', fx + dx, fzc + dz, 2.25, a, b))
    # I/O-Blende des Mainboards
    sub.append(box(io_x0, a, io_z0, io_x1, b, io_z1))
    # Ein-Taster (16 mm) und LED (5 mm)
    sub.append(cyl('y', 195.0, 30.0, 8.1, a, b))
    sub.append(cyl('y', 195.0, 52.0, 2.6, a, b))
    # GPU-Öffnung
    sub.append(box(gpu_open_x0, a, gpu_open_z0, gpu_open_x1, b, gpu_open_z1))
    # Langlöcher für die GPU-Halteleiste (M3 von vorne in die Leiste)
    for cx in ledge_screw_x:
        za, zb = ledge_screw_z - P['ledge_adjust'], ledge_screw_z + P['ledge_adjust']
        sub.append(box(cx - P['m3_clear']/2, a, za, cx + P['m3_clear']/2, b, zb))
        sub.append(cyl('y', cx, za, P['m3_clear']/2, a, b)); sub.append(cyl('y', cx, zb, P['m3_clear']/2, a, b))
    # Lüftungsschlitze (Ansaugung)
    def slots(x0, x1, z0, z1, w=4.0, pitch=9.0):
        x = x0
        while x + w <= x1:
            sub.append(box(x, a, z0, x + w, b, z1)); x += pitch
    if not P['hex_panels']:            # sonst übernehmen die Waben die Ansaugung
        slots(150, 196, 70, 160)
        slots(262, 322, 22, 160)
    return add, sub

def rear_full():
    add, sub, (y0, y1) = panel_common(False)
    a, b = y0 - fz, y1 + fz
    lip = P['psu_lip']
    sub.append(box(psu_x0 + lip, a, psu_z0 + lip, psu_x1 - lip, b, psu_z1 - lip))   # Netzteil
    # ATX-Netzteil: Norm-Schraubenbild (ATX12V Design Guide: 6 mm vom Rand, 138 x 74, viertes Loch bei 114).
    # Löcher für beide Einbaulagen (Lüfter oben/unten) -> 6 Löcher, 4 davon passen immer. Schraube #6-32 UNC.
    for hx, hz in ((6, 6), (144, 6), (6, 80), (144, 80), (120, 6), (30, 80)):
        sub.append(cyl('y', psu_x1 - hx, psu_z0 + hz, P['psu_screw_clear']/2, a, b))
    for side in 'LR':                                                            # Nut läuft hinten offen aus
        for cz in P['dt_z']:
            sub.extend(groove_prims(side, cz, y0 - 1, y1 + 1, extra=P['rh_flare']))
    for fx, fzc in P['fans_rear']:                                                # 2x 120er
        sub.append(cyl('y', fx, fzc, P['fan120_cut']/2, a, b))
        for dx in (-P['fan120_hole']/2, P['fan120_hole']/2):
            for dz in (-P['fan120_hole']/2, P['fan120_hole']/2):
                sub.append(cyl('y', fx + dx, fzc + dz, 2.25, a, b))
    return add, sub

def lid_full():
    add = [box(0, 0, Hw, W, D, H)]
    sub = []
    # alle Deckelschrauben als Senkkopf (Kopf bündig -> bleibt in 4 HE)
    pts = [(wall_tab_cx[side], cy) for side in 'LR' for cy in lid_tab_y]
    pts += [h for (nm, lv, d, a, b, rib) in SEAM_BARS if lv == 'lid' for h in bar_holes(lv, d, a, b)]
    pts += cross_holes('lid') + col_screws()
    for (hx, hy) in pts:
        sub.append(cyl('z', hx, hy, P['m3_clear']/2, Hw - fz, H + fz))
        sub.append(csk(hx, hy, H, 1.7, -1))
    # Lüftung über den GPUs
    x = gpu_open_x0 + 4
    while not P['hex_lid'] and x + 4 <= gpu_open_x1 - 4:   # mit Waben übernehmen diese die Lüftung
        sub.append(box(x, 40, Hw - fz, x + 4, 200, H + fz)); x += 9
    return add, sub

def clip(prims, region):
    """Schneidet ein Teilstück aus: Bereich (x0,y0,x1,y1) – via intersection in SCAD."""
    return prims

# ============================== Kleinteile ==============================
def hdd_cage():
    """Käfig für 2x 3.5"-HDD, von oben bestückbar. Die Platten tragen gedruckte Seitenschienen (hdd_rail),
    werden zwischen die Wände gesenkt und liegen unten auf dem Käfigboden bzw. oben auf den Schienen der
    unteren Platte. Anschläge an den Enden halten sie in Längsrichtung, ein Niederhalter (hdd_clamp) oben.
    Am Boden mit 4x M3 von unten in Einschmelzmuttern in Sockeln (gleiche Lage wie beim ersten Käfig)."""
    add, sub = [], []
    cb = P['cage_base']; rt_, rc = P['hdd_rail_t'], P['hdd_rail_cl']; lip = P['hdd_lip']
    add.append(box(cage_x0, cage_y0, zf, cage_x1, cage_y1, zf + cb))                      # Käfigboden
    for x0, x1 in ((cage_x0, cage_in_x0 + fz), (cage_in_x1 - fz, cage_x1)):               # Seitenwände
        add.append(box(x0, cage_y0, zf, x1, cage_y1, cage_top))
    for (xa, xb) in ((cage_in_x0, cage_in_x0 + rc + rt_ - 0.3), (cage_in_x1 - rc - rt_ + 0.3, cage_in_x1)):   # Endanschläge
        for (ya, yb) in ((cage_y0, cage_y0 + lip), (cage_y1 - lip, cage_y1)):
            add.append(box(xa - fz, ya, zf, xb + fz, yb, cage_top))
    # Pfeiler außen mittig: Einschmelzmutter oben für den Niederhalter. Rechts erst über dem Nutstreifen der
    # Seitenwand (mit 45°-Unterseite), links durchgehend.
    add.append(box(cage_x0 - 4.0, hdd_yc - 7, zf, cage_x0 + fz, hdd_yc + 7, cage_top))
    zp = CAGE_R_NOTCH[1] + 4.5
    add.append(box(cage_x1 - fz, hdd_yc - 7, zp, cage_x1 + 4.0, hdd_yc + 7, cage_top))
    add.append(wedge('y', [(cage_x1 - fz, zp + fz), (cage_x1 + 4.0, zp + fz), (cage_x1 - fz, zp - 4.0)], hdd_yc - 7, hdd_yc + 7))
    # rechte Wand außen ausgespart, wo der Nutstreifen der Seitenwand liegt
    sub.append(box(W - strip_xs - 0.6, cage_y0 - fz, CAGE_R_NOTCH[0], cage_x1 + 5.0, cage_y1 + fz, CAGE_R_NOTCH[1]))
    for cx in ((cage_x0 - 4.0 + cage_in_x0)/2, (cage_x1 + 4.0 + cage_in_x1)/2):
        sub.append(cyl('z', cx, hdd_yc, P['ins_d']/2, cage_top - P['ins_depth'], cage_top + fz))
    # Sockel an den alten Befestigungspunkten, Einschmelzmutter von unten (Schraube kommt durch den Wannenboden)
    for cx, cy in CAGE_FLOOR_HOLES:   # Sockel nur außen an der Wand (innen liegen die Schienen)
        if cx < P['hdd_cx']: add.append(box(cx - 6, cy - 6, zf, cage_x0 + fz, cy + 6, zf + 10))
        else:                add.append(box(cage_x1 - fz, cy - 6, zf, cx + 6, cy + 6, zf + 10))
        sub.append(cyl('z', cx, cy, P['ins_d']/2, zf - fz, zf + P['ins_depth']))
    # Luftöffnung im Käfigboden
    sub.append(box(cage_in_x0 + 14, cage_y0 + 14, zf - fz, cage_in_x1 - 14, cage_y1 - 14, zf + cb + fz))
    return add, sub

def hdd_rail():
    """Seitenschiene für eine 3.5"-Platte (4 Stück, alle gleich; links/rechts durch Drehen).
    Modelliert als linke Schiene der unteren Platte im Käfig. Senkung außen, damit kurze 6-32 reichen."""
    add, sub = [], []
    rt_, rc = P['hdd_rail_t'], P['hdd_rail_cl']
    x0 = cage_in_x0 + rc; x1 = x0 + rt_
    y0, y1 = hdd_yc - hdd_rail_l/2, hdd_yc + hdd_rail_l/2
    z0 = zf + hdd_z0a; z1 = z0 + hdd_rail_h + 0.3   # 2 Schienen übereinander stehen 0,6 mm über den Käfig -> Niederhalter klemmt
    add.append(box(x0, y0, z0, x1, y1, z1))
    for yy in hole_y:
        zc = z0 + P['hdd_side_hole_z']
        sub.append(cyl('x', yy, zc, P['hdd_screw_clear']/2, x0 - fz, x1 + fz))
        sub.append(cyl('x', yy, zc, P['hdd_cbore_d']/2, x0 - fz, x1 - P['hdd_screw_seat']))   # Kopfsenkung außen
    # Griffmulde oben (zum Herausziehen) und Gewichtsersparnis
    sub.append(box(x0 - fz, hdd_yc - 25, z0 + 14, x1 + fz, hdd_yc + 25, z1 - 6))
    return add, sub

def hdd_clamp():
    """Niederhalter quer über den Käfig: drückt die oberen Schienen (bzw. leeren Schienen als Abstandhalter) nach unten."""
    add, sub = [], []
    x0, x1 = cage_x0 - 4.0, cage_x1 + 4.0
    add.append(box(x0, hdd_yc - 7, cage_top, x1, hdd_yc + 7, cage_top + 5.0))
    for cx in ((cage_x0 - 4.0 + cage_in_x0)/2, (cage_x1 + 4.0 + cage_in_x1)/2):
        sub.append(cyl('z', cx, hdd_yc, P['m3_clear']/2, cage_top - fz, cage_top + 5.0 + fz))
        sub.append(csk(cx, hdd_yc, cage_top + 5.0, 1.7, -1))
    return add, sub

def gpu_ledge():
    """Platte an der Front (Langloch-verstellbar) + dünne Ablage für die Slotblech-Laschen
    + 2 Pfosten außerhalb der Karten mit Einschmelzmuttern für die Klemmleiste (gpu_clamp)."""
    add, sub = [], []
    t = P['ledge_plate_t']; st = P['ledge_shelf_t']; sd = P['ledge_shelf_d']; lh = P['ledge_h']; pw = P['ledge_post_w']
    y0 = yi0
    add.append(box(ledge_x0, y0, z_tab - lh, ledge_x1, y0 + t, z_tab))                 # Platte
    add.append(box(ledge_x0, y0 + t - fz, z_tab - st, ledge_x1, y0 + t + sd, z_tab))   # Ablage
    for px0 in (ledge_x0, ledge_x1 - pw):                                              # Pfosten
        add.append(box(px0, y0 + t - fz, z_tab - lh, px0 + pw, y0 + t + sd, z_tab + 1.0))
        sub.append(cyl('z', px0 + pw/2, y0 + t + sd/2, P['ins_d']/2, z_tab + 1.0 - P['ins_depth'], z_tab + 1.0 + fz))
    for cx in ledge_screw_x:                                                           # Einschmelzmuttern von vorne
        sub.append(cyl('y', cx, ledge_screw_z, P['ins_d']/2, y0 - fz, y0 + P['ins_depth']))
    return add, sub

def gpu_clamp():
    """Klemmleiste: drückt die Slotblech-Laschen auf die Ablage, 2 Schrauben in die Pfosten."""
    t = P['ledge_plate_t']; sd = P['ledge_shelf_d']; pw = P['ledge_post_w']; ct = P['clamp_t']
    zb = z_tab + 1.0
    add = [box(ledge_x0, yi0 + t, zb, ledge_x1, yi0 + t + sd, zb + ct)]
    sub = [cyl('z', px0 + pw/2, yi0 + t + sd/2, P['m3_clear']/2, zb - fz, zb + ct + fz) for px0 in (ledge_x0, ledge_x1 - pw)]
    # Aussparung (1 mm) über den Laschen, damit die Leiste plan aufliegt und die Laschen klemmt
    return add, sub

def riser_spacer(row=1):
    """Abstandsleiste mit Langloch über die ganze Schlitzlänge, liegt über der mittleren Schlitzreihe.
    2 Stück (vordere und hintere Lochreihe der Riser-Buchsen), beide Buchsen liegen darauf."""
    rows = riser_slot_rows(); y = rows[row] if row == 1 else rows[4]
    sx0, sx1 = gpu_open_x0 - 6, gpu_open_x1 + 2
    hw_ = P['riser_spacer_w']/2; h = P['riser_spacer_h']
    add = [box(sx0 - 5, y - hw_, zf, sx1 + 5, y + hw_, zf + h)]
    sub = [box(sx0, y - 1.8, zf - fz, sx1, y + 1.8, zf + h + fz)]
    return add, sub

def psu_wall_hex():
    """Wabe in der linken Seitenwand am Bügelpfosten: (Mitte y, Mitte z, Umkreisradius)."""
    af = P['hex_af']; r = af/2/math.cos(math.radians(30))
    best = None
    for q in tub_hex(*tub_full()):
        if q.kind != 'wedge' and q.kind != 'poly': pass
        if q.a[0] != 'x': continue
        b = prim_bbox(q)
        if b[3] > W/2: continue
        yc, zc = (b[1] + b[4])/2, (b[2] + b[5])/2
        if b[2] < psu_strap_z < b[5] and (best is None or abs(yc - psu_strap_y) < abs(best[0] - psu_strap_y)):
            best = (yc, zc)
    return best[0], best[1], r

def psu_strap():
    """Bügel über dem Netzteil-Lüfter. Links: dreieckiger Zapfen (Form der Wabenspitze) greift waagrecht in die
    Wabe der Seitenwand direkt über dem Bügelpfosten und hält den Bügel nach unten – keine Schraube nötig.
    Rechts: 1x M3 in die Einschmelzmutter des freistehenden Pfostens (hält auch den Zapfen in der Wabe)."""
    add, sub = [], []
    x0, x1 = psu_sp_x[0][0] + 0.3, psu_sp_x[1][1]
    w, t = P['psu_strap_w'], P['psu_strap_t']
    z0, z1 = psu_strap_z, psu_strap_z + t
    add.append(box(x0, psu_strap_y - w/2, z0, x1, psu_strap_y + w/2, z1))
    # Zapfen in die Wabe: Wabenspitze oberhalb der Bügel-Unterkante, 0,5 mm kleiner
    hy, hz, r = psu_wall_hex(); c = P['psu_peg_clear']
    af2 = P['hex_af']/2 - c; rr = r - c/math.cos(math.radians(30))
    ztop = hz + rr                                   # Spitze
    zside = hz + rr/2                                # obere Ecke der senkrechten Seiten
    zb = z0
    if zb < zside:
        pts = [(hy - af2, zb), (hy + af2, zb), (hy + af2, zside), (hy, ztop), (hy - af2, zside)]
    else:
        hw_ = af2*(ztop - zb)/(ztop - zside)
        pts = [(hy - hw_, zb), (hy + hw_, zb), (hy, ztop)]
    add.append(poly('x', pts, P['psu_peg_x0'], x0 + 5.0))
    ylo = min(hy - af2, psu_strap_y - w/2)
    add.append(box(x0, ylo, z0, x0 + 5.0, psu_strap_y + w/2, z1))   # verbreitertes Bügelende über dem Pfosten
    # rechts: Schraube
    a, b = psu_sp_x[1]
    sub.append(cyl('z', (a + b)/2, psu_strap_y, P['m3_clear']/2, z0 - fz, z1 + fz))
    sub.append(csk((a + b)/2, psu_strap_y, z1, 1.7, -1))
    return add, sub

def psu_clamp():
    add, sub = [], []
    cx0, cx1 = psu_x0 + 35, psu_x1 - 35
    yb = psu_y0
    add.append(box(cx0, yb - 22, zf, cx1, yb, zf + 5))
    add.append(box(cx0, yb - 6, zf, cx1, yb, psu_z0 + 25))
    for cx in (psu_x0 + 50, psu_x1 - 50):
        sub.append(box(cx - P['m3_clear']/2, yb - 19, zf - fz, cx + P['m3_clear']/2, yb - 9, zf + 5 + fz))
    return add, sub

# ============================== Teile-Liste ==============================
def quarter(name, desc, src, xr, yr):
    pt = Part(name, desc); pt.add, pt.sub = src; pt.clip = (xr, yr); return pt

# --- Puzzle-Schwalbenschwänze an den Teilungsnähten (zusätzlich zu den Laschen) ---
PZ = dict(neck=10.0, head=16.0, depth=8.0, clear=0.25)
def _pz_pts(seam_axis, s, u, sign, grow=0.0):
    """Trapez (Hals an der Naht, Kopf beim Nachbarn). seam_axis 'x': Naht x=s, u entlang der 2. Achse.
    sign +1: Lasche zeigt in +Richtung. Rückgabe Punkte (Naht-Achse, u-Achse) -> passend sortiert."""
    n, h, d = PZ['neck']/2 + grow, PZ['head']/2 + grow, PZ['depth'] + grow
    a0 = s - sign*fz*10
    pts = [(a0, u - n), (s + sign*d, u - h), (s + sign*d, u + h), (a0, u + n)]
    return pts
def puzzle(parts_by_name, owner, receiver, plane, seam_axis, s, u, sign, rng):
    """Lasche gehört 'owner', 'receiver' bekommt die passende Aussparung (mit Spiel)."""
    pts = _pz_pts(seam_axis, s, u, sign)
    pts_g = _pz_pts(seam_axis, s, u, sign, PZ['clear'])
    if seam_axis == 'y':                     # Naht y=s: Punkte sind (y,u) -> (u,y) tauschen
        pts = [(b, a) for a, b in pts]; pts_g = [(b, a) for a, b in pts_g]
    o = parts_by_name[owner]; r = parts_by_name[receiver]
    o.clip = clip_list(o.clip) + [(plane, pts, rng)]
    ax = {'xy': 'z', 'xz': 'y'}[plane]
    r.sub = list(r.sub) + [poly(ax, pts_g, rng[0] - fz, rng[1] + fz)]
def clip_list(c):
    if isinstance(c, list): return c
    (x0, x1), (y0, y1) = c; return [(x0, x1, y0, y1, -50.0, 400.0)]

def _ov(a0, a1, b0, b1): return a0 < b1 and b0 < a1
def tub_hex(add, sub):
    """Waben-Durchbrüche in Boden und Seitenwänden; massive Bereiche um alle Anbauten/Bohrungen bleiben."""
    af, rib, k = P['hex_af'], P['hex_rib'], P['hex_keep']
    r = af/2/math.cos(math.radians(30))           # Umkreisradius
    pu, pv = af + rib, (af + rib)*math.sqrt(3)/2  # Raster: Spalten / Reihen
    keep = [prim_bbox(q) for q in add[3:]] + [prim_bbox(q) for q in sub]
    def grid(u0, u1, v0, v1):
        out = []; j = 0; v = v0 + r
        while v + r <= v1:
            u = u0 + af/2 + (pu/2 if j % 2 else 0)
            while u + af/2 <= u1: out.append((u, v)); u += pu
            v += pv; j += 1
        return out
    def near_seam(u, axis_is_x):
        return abs(u - (sx if axis_is_x else sy)) < P['hex_seam'] + r
    holes = []
    if P['hex_floor']:
        for (cx, cy) in grid(xi0 + 8, xi1 - 8, yi0 + 10, yi1 - 10):     # Waben: Spitze in y
            if abs(cx - sx) < P['hex_seam'] + af/2 or abs(cy - sy) < P['hex_seam'] + r: continue
            bb = (cx - af/2 - k, cy - r - k, cx + af/2 + k, cy + r + k)
            if any(_ov(bb[0], bb[2], q[0], q[3]) and _ov(bb[1], bb[3], q[1], q[4]) and q[2] < fl + 0.5 for q in keep): continue
            holes.append(poly('z', [(cx + r*math.sin(math.radians(60*i)), cy + r*math.cos(math.radians(60*i))) for i in range(6)], -fz, fl + fz))
    if P['hex_walls']:
        for (x0, x1) in ((0, wall), (W - wall, W)):
            st = 0.0   # Streifen ohne 45°-Unterseite
            blocked = sorted([(0, fl + 6)] + [(c - strip_half - st, c + strip_half) for c in P['dt_z']] + [(Hw - 6, Hw)])
            bands = [(a[1] + k, b[0] - k) for a, b in zip(blocked, blocked[1:]) if b[0] - a[1] - 2*k >= 2*r]
            cand = []
            for (z0, z1) in bands:                                     # Reihen je freiem Band, mittig
                n = int((z1 - z0 - 2*r)//pv) + 1; zc0 = (z0 + z1)/2 - (n - 1)*pv/2
                for j in range(n):
                    cand += [(u, zc0 + j*pv) for (u, _) in grid(yi0 + 12 + (pu/2 if j % 2 else 0), yi1 - 12, 0, 2*r)]
            for (cy, cz) in cand:  # Spitze nach oben/unten -> 60°-Flanken, ohne Support
                if abs(cy - sy) < P['hex_seam'] + af/2: continue
                bb = (cy - af/2 - k, cz - r - k, cy + af/2 + k, cz + r + k)
                if any(_ov(x0 + 0.05, x1 - 0.05, q[0], q[3]) and _ov(bb[0], bb[2], q[1], q[4]) and _ov(bb[1], bb[3], q[2], q[5]) for q in keep): continue
                holes.append(poly('x', [(cy + r*math.sin(math.radians(60*i)), cz + r*math.cos(math.radians(60*i))) for i in range(6)], x0 - fz, x1 + fz))
    return holes

HEX_COUNT = {}
def hex_fill(axis, u0, u1, v0, v1, t0, t1, keep, point='v', seams_u=(), seams_v=(), tag=''):
    """Waben-Durchbrüche in einer ebenen Platte (Normale = axis). u, v = die beiden anderen Achsen in
    Reihenfolge (x,y | y,z | x,z). point: Achse, in die die Wabenspitzen zeigen (beim Druck nach oben ->
    60°-Flanken, ohne Support). keep: Bounding-Boxen, die massiv bleiben (+ hex_keep Abstand).
    Lange Keep-Bereiche (über die halbe Breite) teilen die Fläche in Bänder; die Waben sitzen mittig je Band."""
    af, rib, k = P['hex_af'], P['hex_rib'], P['hex_keep']
    r = af/2/math.cos(math.radians(30))
    ti = {'x': 0, 'y': 1, 'z': 2}[axis]; ui, vi = [i for i in range(3) if i != ti]
    KB = [(q[ui], q[ui + 3], q[vi], q[vi + 3], q[ti], q[ti + 3]) for q in keep]
    KB = [b for b in KB if _ov(t0 - 0.5, t1 + 0.5, b[4], b[5])]   # auch Anbauten, die nur an der Fläche anliegen (Federn, Dome)
    blocked = sorted([(-1e9, v0)] + [(b[2], b[3]) for b in KB if min(b[1], u1) - max(b[0], u0) > 0.5*(u1 - u0)] + [(v1, 1e9)])
    merged = []
    for a, b in blocked:
        if merged and a <= merged[-1][1]: merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else: merged.append((a, b))
    bands = [(a[1] + k, b[0] - k) for a, b in zip(merged, merged[1:])]
    hu, hv = (af/2, r) if point == 'v' else (r, af/2)          # halbe Ausdehnung der Wabe in u / v
    cand = []
    for lo, hi in bands:
        if hi - lo < 2*hv: continue
        if point == 'v':        # Reihen entlang u, Reihenabstand (af+rib)*sqrt3/2
            pv, pu = (af + rib)*math.sqrt(3)/2, af + rib
            n = int((hi - lo - 2*hv)//pv) + 1; vc = (lo + hi)/2 - (n - 1)*pv/2
            for j in range(n):
                u = u0 + k + hu + (pu/2 if j % 2 else 0)
                while u + hu + k <= u1: cand.append((u, vc + j*pv)); u += pu
        else:                   # Spalten entlang v, Spaltenabstand (af+rib)*sqrt3/2
            pu, pv = (af + rib)*math.sqrt(3)/2, af + rib
            h = hi - lo - 2*hv
            n = int(h//pv) + 1; odd = h >= (n - 1)*pv + pv/2
            vc = (lo + hi)/2 - ((n - 1)*pv + (pv/2 if odd else 0))/2
            u = u0 + k + hu; j = 0
            while u + hu + k <= u1:
                for i in range(n if (j % 2 == 0 or odd) else n - 1):
                    cand.append((u, vc + i*pv + (pv/2 if j % 2 else 0)))
                u += pu; j += 1
    out = []
    for (cu, cv) in cand:
        if any(abs(cu - s_) < P['hex_seam'] + hu for s_ in seams_u) or any(abs(cv - s_) < P['hex_seam'] + hv for s_ in seams_v): continue
        bb = (cu - hu - k, cu + hu + k, cv - hv - k, cv + hv + k)
        if any(_ov(bb[0], bb[1], b[0], b[1]) and _ov(bb[2], bb[3], b[2], b[3]) for b in KB): continue
        ang0 = 0 if point == 'v' else 90
        pts = [(cu + r*math.sin(math.radians(ang0 + 60*i)), cv + r*math.cos(math.radians(ang0 + 60*i))) for i in range(6)]
        out.append(poly(axis, pts, t0 - fz, t1 + fz))
    HEX_COUNT[tag] = HEX_COUNT.get(tag, 0) + len(out)
    return out

PARTS = []
tub = tub_full()
tub = (tub[0], tub[1] + tub_hex(*tub))
HEX_COUNT['Wanne'] = len(tub[1]) - len(tub_full()[1])
EPS = 0.0
def tub_split(src):
    """Teilt die Wanne in Boden (inkl. Kante) und Seitenwände (mit allem, was innen an der Wand hängt)."""
    add, sub = src
    wall_add, floor_add = [], []
    for i, q in enumerate(add):
        b = prim_bbox(q)
        on_wall = (b[0] < xi0 - 0.001 or b[3] > xi1 + 0.001) and b[5] > fl + 0.5
        if getattr(q, 'floor_owned', False): on_wall = False
        (wall_add if (i in (1, 2) or (i > 2 and on_wall)) else floor_add).append(q)
    wall_sub = [q for q in sub if not getattr(q, 'floor_only', False)]
    return (floor_add, sub), (wall_add, wall_sub)
tub_floor, tub_wall = tub_split(tub)
g_ = P['tub_gap']
PARTS += [quarter('tub_fl', 'Boden vorne links',  tub_floor, (xi0 + g_, sx), (yi0 - 1, sy)),
          quarter('tub_fr', 'Boden vorne rechts', tub_floor, (sx, xi1 - g_), (yi0 - 1, sy)),
          quarter('tub_rl', 'Boden hinten links', tub_floor, (xi0 + g_, sx), (sy, yi1 + 1)),
          quarter('tub_rr', 'Boden hinten rechts',tub_floor, (sx, xi1 - g_), (sy, yi1 + 1))]
for _p in PARTS[-4:]: _p.tight = True
for nm, ds, xr, yr, rot in (('wall_fl', 'Seitenwand vorne links',  (-1, sx), (yi0 - 1, sy), 'side'),
                            ('wall_fr', 'Seitenwand vorne rechts', (sx, W + 1), (yi0 - 1, sy), 'side_r'),
                            ('wall_rl', 'Seitenwand hinten links', (-1, sx), (sy, yi1 + 1), 'side'),
                            ('wall_rr', 'Seitenwand hinten rechts',(sx, W + 1), (sy, yi1 + 1), 'side_r')):
    pt = quarter(nm, ds, tub_wall, xr, yr); pt.print_rot = rot; pt.tight = True; PARTS.append(pt)
fr = front_full(); rr = rear_full(); ld = lid_full()
def _panel_hex(src, is_front):
    add, sub = src; y0, y1 = (0.0, ft) if is_front else (D - rt, D)
    keep = [prim_bbox(q) for q in add[1:] + sub]
    seams = [sx] if is_front else list(P['rear_splits'])
    return (add, sub + hex_fill('y', 10, W - 10, 8, Hw - 8, y0, y1, keep, 'v', seams_u=seams, tag='Front' if is_front else 'Rueck'))
if P['hex_panels']:
    fr = _panel_hex(fr, True); rr = _panel_hex(rr, False)
if P['hex_lid']:
    ld = (ld[0], ld[1] + hex_fill('z', wall + 10, W - wall - 10, ft + 10, D - rt - 10, Hw, H,
                                 [prim_bbox(q) for q in ld[1]], 'v', seams_u=[sx], seams_v=[lsy], tag='Deckel'))
for nm, ds, src, xr in (('front_l', 'Frontplatte links', fr, (-30, sx)), ('front_r', 'Frontplatte rechts', fr, (sx, W + 30)),
                        ('rear_l', 'Rückplatte links', rr, (-1, P['rear_splits'][0])), ('rear_m', 'Rückplatte Mitte', rr, (P['rear_splits'][0], P['rear_splits'][1])),
                        ('rear_r', 'Rückplatte rechts', rr, (P['rear_splits'][1], W + 1))):
    pt = Part(nm, ds); pt.add, pt.sub = src; pt.clip = (xr, (-1, D + 1)); pt.print_rot = 'front' if nm.startswith('front') else 'rear'
    PARTS.append(pt)
for nm, ds, xr, yr in (('lid_fl', 'Deckel vorne links', (-1, sx), (-1, lsy)), ('lid_fr', 'Deckel vorne rechts', (sx, W + 1), (-1, lsy)),
                       ('lid_rl', 'Deckel hinten links', (-1, sx), (lsy, D + 1)), ('lid_rr', 'Deckel hinten rechts', (sx, W + 1), (lsy, D + 1))):
    pt = Part(nm, ds); pt.add, pt.sub = ld; pt.clip = (xr, yr); PARTS.append(pt)
# Puzzle-Laschen setzen
_pb = {p.name: p for p in PARTS}
def _alt(i): return 1 if i % 2 == 0 else -1
for i, yy in enumerate(PZ_POS[('floor', 'y')]):                          # Boden, Naht x = split_x
    l, r_ = ('tub_fl', 'tub_fr') if yy < sy else ('tub_rl', 'tub_rr')
    o, rc = (l, r_) if _alt(i) > 0 else (r_, l)
    puzzle(_pb, o, rc, 'xy', 'x', sx, yy, _alt(i), (-1.0, fl))
for i, xx in enumerate(PZ_POS[('floor', 'x')]):                          # Boden, Naht y = split_y
    f, b = ('tub_fl', 'tub_rl') if xx < sx else ('tub_fr', 'tub_rr')
    o, rc = (f, b) if _alt(i) > 0 else (b, f)
    puzzle(_pb, o, rc, 'xy', 'y', sy, xx, _alt(i), (-1.0, fl))
for i, yy in enumerate(PZ_POS[('lid', 'y')]):                            # Deckel, Naht x
    l, r_ = ('lid_fl', 'lid_fr') if yy < lsy else ('lid_rl', 'lid_rr')
    o, rc = (l, r_) if _alt(i) > 0 else (r_, l)
    puzzle(_pb, o, rc, 'xy', 'x', sx, yy, _alt(i), (Hw - 1.0, H + 1.0))
for xx in PZ_POS[('lid', 'x')]:                                          # Deckel, Naht y (Laschen alle am vorderen Teil)
    f, b = ('lid_fl', 'lid_rl') if xx < sx else ('lid_fr', 'lid_rr')
    puzzle(_pb, f, b, 'xy', 'y', lsy, xx, 1, (Hw - 1.0, H + 1.0))
for i, zz in enumerate([30.0, 60.0, 120.0]):                             # Frontplatte, Naht x
    o, rc = ('front_l', 'front_r') if _alt(i) > 0 else ('front_r', 'front_l')
    puzzle(_pb, o, rc, 'xz', 'x', sx, zz, _alt(i), (-1.0, ft))
for seam, lst, a, b in ((P['rear_splits'][0], [(40.0, 1), (125.0, -1)], 'rear_l', 'rear_m'),
                        (P['rear_splits'][1], [(20.0, 1), (160.0, -1)], 'rear_m', 'rear_r')):   # Rückplatte
    for zz, sg in lst:
        o, rc = (a, b) if sg > 0 else (b, a)
        puzzle(_pb, o, rc, 'xz', 'x', seam, zz, sg, (D - rt, D + 1.0))

for nm, ds, fn, rot in (('hdd_cage', 'HDD-Käfig 2x 3.5"', hdd_cage, None), ('gpu_ledge', 'GPU-Halteleiste (Slotblech-Laschen)', gpu_ledge, 'front'),
                        ('gpu_clamp', 'GPU-Klemmleiste', gpu_clamp, None), ('psu_strap', 'Netzteil-Bügel über dem Lüfter', psu_strap, None),
                        ('hdd_rail', 'HDD-Seitenschiene (4x: 2 je Platte)', hdd_rail, 'side_r'), ('hdd_clamp', 'HDD-Niederhalter', hdd_clamp, None),
                        ('riser_spacer', 'Abstandsleiste 6 mm unter den Riser-Buchsen (2x)', riser_spacer, None)):
    pt = Part(nm, ds); pt.add, pt.sub = fn(); pt.clip = None; pt.print_rot = rot; PARTS.append(pt)
    if nm in ('hdd_rail',): pt.count = 4
    if nm == 'riser_spacer': pt.count = 2

def rail_full(side):
    """Durchgehende Schiene je Seite (vorne Rackohr, hinten Anschraubplatte am Alu-Profil), mit den ovalen
    Federn über die ganze Gehäuselänge. Wird danach in 3 druckbare Teile mit Zapfenstößen zerlegt."""
    add, sub = [], []
    fx0, fx1 = flange_x
    py0 = P['ear_plate_y']; py1 = py0 + P['ear_plate_t']               # Ohrplatte; py1 = Vorderkante 19"-Schiene
    ys = py1 + P['rear_slot_y']                                         # Mitte hintere Nut
    xf = -P['rear_slot_face']                                           # Nutfläche Profil
    rz0, rz1 = P['rail_z']
    fl0, fl1 = ys - P['rh_flange_l']/2, ys + P['rh_flange_l']/2
    # Ohrplatte vorne (volle Höhe für die Rackschrauben)
    add.append(box(-ear_w, py0, 0, -P['ear_gap'], py1, H))
    # Schiene
    add.append(box(fx0, py1 - fz, rz0, fx1, fl1, rz1))
    for cz in P['dt_z']:
        add.extend(tongue_prims('L', cz, py1 - fz, D + 5))
    # hinten: Steg nach außen + Anschraubplatte an der Profil-Nut
    add.append(box(xf, fl0, P['rh_z'][0], fx0 + fz, fl1, P['rh_z'][1]))      # Anschraubplatte, voll mit der Schiene verbunden
    # Rack-Langlöcher + Einschmelzmuttern für die Front-Laschen
    a, b = py0 - fz, py1 + fz
    sw, sh = P['rack_slot']; cxh = W/2 - P['rack_hole_pitch']/2
    for cz in P['rack_hole_z']:
        sub.append(box(cxh - sw/2 + sh/2, a, cz - sh/2, cxh + sw/2 - sh/2, b, cz + sh/2))
        sub.append(cyl('y', cxh - sw/2 + sh/2, cz, sh/2, a, b)); sub.append(cyl('y', cxh + sw/2 - sh/2, cz, sh/2, a, b))
    for cz in P['lock_z']:
        sub.append(cyl('y', lock_x('L'), cz, P['ins_d']/2, py0 - fz, py0 + P['ins_depth']))
    # M5-Langlöcher (Tiefe +-rh_adjust) + Zugang für den Schraubendreher durch die Schiene
    for cz in P['rh_slot_z']:
        ya, yb = ys - P['rh_adjust'], ys + P['rh_adjust']
        sub.append(box(xf - fz, ya, cz - P['m5_clear']/2, xf + P['rh_flange_t'] + fz, yb, cz + P['m5_clear']/2))
        sub.append(cyl('x', ya, cz, P['m5_clear']/2, xf - fz, xf + P['rh_flange_t'] + fz))
        sub.append(cyl('x', yb, cz, P['m5_clear']/2, xf - fz, xf + P['rh_flange_t'] + fz))
        sub.append(box(fx0 - fz, ya, cz - P['rh_access_d']/2, fx1 + 6, yb, cz + P['rh_access_d']/2))
        sub.append(cyl('x', ya, cz, P['rh_access_d']/2, fx0 - fz, fx1 + 6)); sub.append(cyl('x', yb, cz, P['rh_access_d']/2, fx0 - fz, fx1 + 6))
    # Stoß-Schrauben: je Stoß 1x schräg von oben, 1x schräg von unten (durch die Gabel-Zinke in den Zapfen)
    ang = math.radians(P['joint_screw_angle']); xm = (fx0 + fx1)/2; Ls = P['joint_screw_len']
    for yj in P['rail_joints']:
        for top in (True, False):
            dz = -math.cos(ang) if top else math.cos(ang)
            d = (0.0, -math.sin(ang), dz)                       # schräg nach vorne in den Zapfen des vorderen Teils
            z_start = rz1 + 1 if top else rz0 - 1
            y_start = yj + P['tenon_l'] - 2
            p0 = (xm, y_start, z_start)
            ti = P['tenon_inset']
            l_clear = (ti + 1)/math.cos(ang)                     # Durchgangsloch in der Zinke
            sub.append(acyl(p0, d, P['m3_clear']/2, l_clear))
            p1 = (xm, y_start + d[1]*l_clear, z_start + d[2]*l_clear)
            sub.append(acyl(p1, d, P['m3_pilot']/2, Ls - l_clear + 3))   # Vorbohrung im Zapfen (selbstschneidend)
    return _mir(side, add), _mir(side, sub)

def rail_segments():
    """Clip-Bereiche der 3 Teile. Stoß: rechteckiger Zapfen (Teil davor) in der Gabel (Teil dahinter) +
    Schwalbenschwanz-Schlüssel am Zapfenende -> die Teile können in Längsrichtung nicht auseinander.
    Zusammenstecken seitlich (quer zur Schiene), dann schräg von oben/unten verschrauben."""
    j = P['rail_joints']; tl = P['tenon_l']; ti = P['tenon_inset']; c = P['joint_clear']
    kl, kr, kt = P['key_l'], P['key_root'], P['key_tip']
    rz0, rz1 = P['rail_z']; X0, X1 = CLIP_X; Z0, Z1 = -10.0, H + 10.0
    zt0, zt1 = rz0 + ti, rz1 - ti; zc = (rz0 + rz1)/2
    def tenon(yj):
        y1 = yj + tl
        return [(X0, X1, yj - fz, y1 - c + fz, zt0 + c, zt1 - c),
                ('yz', [(y1 - c, zc - kr/2 + c), (y1 + kl - c, zc - kt/2 + c), (y1 + kl - c, zc + kt/2 - c), (y1 - c, zc + kr/2 - c)])]
    def fork_and_socket(yj):
        y1 = yj + tl
        return [(X0, X1, yj, y1, Z0, zt0), (X0, X1, yj, y1, zt1, Z1),
                ('yz', [(y1, Z0), (y1 + kl, Z0), (y1 + kl, zc - kt/2), (y1, zc - kr/2)]),    # unter dem Schlüssel
                ('yz', [(y1, zc + kr/2), (y1 + kl, zc + kt/2), (y1 + kl, Z1), (y1, Z1)])]    # über dem Schlüssel
    yend = 2000.0
    segs = []
    names = [('1', 'Teil 1 vorne (mit Rackohr)'), ('2', 'Teil 2'), ('3', 'Teil 3'), ('4', 'Teil 4 hinten (am Alu-Profil)')]
    for k in range(len(j) + 1):
        reg = []
        if k == 0: reg += [(X0, X1, -100.0, j[0], Z0, Z1)]
        else:      reg += fork_and_socket(j[k - 1]) + [(X0, X1, j[k - 1] + tl + kl, j[k] if k < len(j) else yend, Z0, Z1)]
        if k < len(j): reg += tenon(j[k])
        segs.append((names[k][0], names[k][1], reg, 'flat' if 0 < k < len(j) else None))
    return segs

for side in 'LR':
    ra, rs = rail_full(side)
    if P['hex_rails']:
        fb = prim_bbox(ra[1])                                   # Schienen-Steg (Flansch)
        keep = [prim_bbox(q) for q in ra[:1] + ra[2:] + rs]
        for yj in P['rail_joints']:                             # Zapfen/Gabel/Schlüssel am Stoß bleiben massiv
            keep.append((-1e3, yj - 6, -1e3, 1e3, yj + P['tenon_l'] + P['key_l'] + 6, 1e3))
        e = P['hex_rail_edge']
        rs = rs + hex_fill('x', fb[1] + 4, fb[4] - 4, fb[2] + e, fb[5] - e, fb[0], fb[3], keep, 'u', tag='Schienen')
    for key, ds, clip, rot in rail_segments():
        pt = Part(f"rail_{side.lower()}_{key}", f"Schiene {'links' if side == 'L' else 'rechts'} {ds}")
        pt.add, pt.sub = ra, rs; pt.clip = clip; pt.tight = True
        if rot == 'flat': pt.print_rot = 'side' if side == 'L' else 'side_r'   # liegend auf der Außenfläche (kein Warping)
        elif key == '1':  pt.print_rot = 'front'                                # aufrecht auf dem Rackohr stehend (Waben-Spitzen zeigen nach oben)
        elif key == '4':  pt.print_rot = 'rear'                                 # aufrecht auf dem hinteren Ende stehend
        else:             pt.print_rot = rot; pt.ears = 'rail'
        PARTS.append(pt)

def handle(side):
    """Griff vorne: 2 Füße am Panel + Griffstange, 35 mm vor der Front."""
    # Griff-Füße sitzen auf den Schrauben der Wandlaschen: eine M3 von vorne durch Griff + Frontplatte
    # in die Einschmelzmutter der Wandlasche (Kopf versenkt im Griff-Fuß).
    hx = wall_tab_cx[side]; hz = front_wall_tab_z[side]
    w, f, rch, bar = P['handle_w'], P['handle_foot'], P['handle_reach'], P['handle_bar']
    z0, z1 = hz[0] - f/2, hz[1] + f/2
    add = [box(hx - w/2, -rch, z0, hx + w/2, -fz, z0 + f), box(hx - w/2, -rch, z1 - f, hx + w/2, -fz, z1),
           box(hx - w/2, -rch, z0, hx + w/2, -rch + bar, z1)]
    sub = []
    for cz in hz:
        sub.append(cyl('y', hx, cz, P['m3_clear']/2, -12.0, fz))           # Schaft (Kopf liegt bei y = -12)
        sub.append(cyl('y', hx, cz, 3.4, -rch - fz, -12.0))                 # Senkung für Kopf + Schraubendreher
    return add, sub

for nm, ds, side in (('handle_l', 'Griff vorne links', 'L'), ('handle_r', 'Griff vorne rechts', 'R')):
    pt = Part(nm, ds); pt.add, pt.sub = handle(side); pt.clip = None; pt.print_rot = 'side'; PARTS.append(pt)

# Verbindungslaschen (lokal definiert)
def seam_bar_flat(level, d, a, b, rib):
    """Nahtleiste lokal: u entlang der Leiste (0..L), v quer (0..30, Naht bei 15), w Dicke; Rippe 4 mm in der Mitte."""
    L = b - a
    add = [box(0, 0, 0, L, bar_W, bar_t), box(0, bar_W/2 - 2, bar_t - fz, L, bar_W/2 + 2, bar_t + rib)]
    sub = []
    s_ = seam_of(level, d)
    for (hx, hy) in bar_holes(level, d, a, b):
        u = (hy if d == 'y' else hx) - a; v = bar_W/2 + ((hx - s_) if d == 'y' else (hy - s_))
        sub.append(cyl('z', u, v, P['m3_clear']/2, -fz, bar_t + fz))
    return add, sub
def cross_flat(level):
    """Kreuzstück an der Nahtkreuzung (lokal: Mitte bei (A,A), A = Armlänge)."""
    A = CROSS_ARM; h = bar_W/2
    add = [box(0, A - h, 0, 2*A, A + h, bar_t), box(A - h, 0, 0, A + h, 2*A, bar_t)]
    cxy = (sx, sy if level == 'floor' else lsy)
    sub = [cyl('z', hx - cxy[0] + A, hy - cxy[1] + A, P['m3_clear']/2, -fz, bar_t + fz) for (hx, hy) in cross_holes(level) + col_screws()]
    return add, sub
def column_part():
    """Mittelsäule 24x24 vom Boden-Kreuzstück bis zum Deckel-Kreuzstück, je 4 Einschmelzmuttern M3 oben/unten."""
    z0, z1 = zf + bar_t, Hw - bar_t
    hgt = z1 - z0; w = col_w
    add = [box(0, 0, 0, w, w, hgt)]
    sub = []
    for (hx, hy) in col_screws():
        u, v = hx - col_xy[0] + w/2, hy - col_xy[1] + w/2
        sub.append(cyl('z', u, v, P['ins_d']/2, -fz, P['ins_depth']))
        sub.append(cyl('z', u, v, P['ins_d']/2, hgt - P['ins_depth'], hgt + fz))
    return add, sub
def wall_plate_flat():
    hgt = wall_plate_z[1] - wall_plate_z[0]
    add = [box(0, 0, 0, wall_plate_w, hgt, P['splice_t'])]
    sub = [cyl('z', wall_plate_w/2 + dx, zz - wall_plate_z[0], P['m3_clear']/2, -fz, P['splice_t'] + fz)
           for dx in (-bar_hole_off_W, bar_hole_off_W) for zz in (wall_plate_z[0] + 8, wall_plate_z[1] - 8)]
    return add, sub
def _hex(cx, cy, af, z0, z1):
    r = af/2/math.cos(math.radians(30))
    return poly('z', [(cx + r*math.cos(math.radians(60*k)), cy + r*math.sin(math.radians(60*k))) for k in range(6)], z0, z1)
def panel_bar_flat(inner=True):
    L = 2*panel_bar_hole_dx + 14; t = PB_IN_T if inner else PB_OUT_T
    add = [box(0, 0, 0, L, 16, t)]
    sub = []
    for dx in (-panel_bar_hole_dx, panel_bar_hole_dx):
        sub.append(cyl('z', L/2 + dx, 8, M4_CLEAR/2, -fz, t + fz))
        if inner:   # M4-Mutter oben eingelassen (Seite weg von der Platte) -> von außen ohne Schlüssel schraubbar
            sub.append(_hex(L/2 + dx, 8, M4_NUT_AF + 0.4, t - M4_NUT_H - 0.2, t + fz))
    return add, sub
for (nm, lv, d, a, b, rib) in SEAM_BARS:
    pt = Part(nm, f"Nahtleiste {'Boden' if lv == 'floor' else 'Deckel'} {a:.0f}-{b:.0f} (Rippe {rib:.0f} mm)")
    pt.add, pt.sub = seam_bar_flat(lv, d, a, b, rib); pt.clip = None; pt.local = True; PARTS.append(pt)
for nm, ds, fn, cnt in (('cross_floor', 'Kreuzstück Boden (Nahtkreuzung)', lambda: cross_flat('floor'), 1),
                        ('cross_lid', 'Kreuzstück Deckel (Nahtkreuzung)', lambda: cross_flat('lid'), 1),
                        ('column', 'Mittelsäule Boden <-> Deckel', column_part, 1),
                        ('wall_plate', 'Wand-Verbindungsplatte (2x)', wall_plate_flat, 2),
                        ('panel_bar_in', 'Nahtlasche innen (M4-Mutter eingelassen)', lambda: panel_bar_flat(True), len(panel_bar_list(True)) + len(panel_bar_list(False))),
                        ('panel_bar_out', 'Nahtlasche außen', lambda: panel_bar_flat(False), len(panel_bar_list(True)) + len(panel_bar_list(False)))):
    pt = Part(nm, ds); pt.add, pt.sub = fn(); pt.clip = None; pt.count = cnt; pt.local = True; PARTS.append(pt)

# Montage-Positionen der Laschen (für Ansicht & Kollisionscheck): Liste (part, translate, rot)
def splice_instances():
    """(part, R(3x3), t) – Montagelage der lokal definierten Verbinder."""
    I = [[1,0,0],[0,1,0],[0,0,1]]; Rz = [[0,-1,0],[1,0,0],[0,0,1]]
    inst = []
    for (nm, lv, d, a, b, rib) in SEAM_BARS:
        s_ = seam_of(lv, d)
        if lv == 'floor':
            if d == 'y': inst.append((nm, [[0,-1,0],[1,0,0],[0,0,1]], (s_ + bar_W/2, a, zf)))
            else:        inst.append((nm, I, (a, s_ - bar_W/2, zf)))
        else:            # Rippe nach unten
            if d == 'y': inst.append((nm, [[0,1,0],[1,0,0],[0,0,-1]], (s_ - bar_W/2, a, Hw)))
            else:        inst.append((nm, [[1,0,0],[0,-1,0],[0,0,-1]], (a, s_ + bar_W/2, Hw)))
    A = CROSS_ARM
    inst.append(('cross_floor', I, (sx - A, sy - A, zf)))
    inst.append(('cross_lid', [[1,0,0],[0,-1,0],[0,0,-1]], (sx - A, lsy + A, Hw)))
    inst.append(('column', I, (col_xy[0] - col_w/2, col_xy[1] - col_w/2, zf + bar_t)))
    # Wandplatten: lokal u->y, v->z, w->x
    Rw = [[0,0,1],[1,0,0],[0,1,0]]
    inst.append(('wall_plate', Rw, (xi0, sy - wall_plate_w/2, wall_plate_z[0])))
    inst.append(('wall_plate', Rw, (xi1 - P['splice_t'], sy - wall_plate_w/2, wall_plate_z[0])))
    # Nahtlaschen Front/Rück: lokal u->x, v->z, w->y
    Rp = [[1,0,0],[0,0,1],[0,1,0]]
    Lp = 2*panel_bar_hole_dx + 14
    Rq = [[-1,0,0],[0,0,-1],[0,-1,0]]                           # gedreht: Lasche-Unterseite zeigt nach +y (Rückplatte innen)
    for seam, cz in panel_bar_list(True):                       # Frontplatte: innen (Mutter zum Gehäuseinneren) + außen
        inst.append(('panel_bar_in', Rp, (seam - Lp/2, yi0, cz - 8)))
        inst.append(('panel_bar_out', Rp, (seam - Lp/2, -PB_OUT_T, cz - 8)))
    for seam, cz in panel_bar_list(False):                      # Rückplatte: innen + außen
        inst.append(('panel_bar_in', Rq, (seam + Lp/2, yi1, cz + 8)))
        inst.append(('panel_bar_out', Rp, (seam - Lp/2, D, cz - 8)))
    return inst

# ============================== Nicht gedruckte Komponenten (Kollisionscheck) ==============================
def components():
    c = {}
    c['mainboard'] = [box(mbx0, mby0, mbz0, mbx0 + P['mb_w'], mby0 + P['io_zone_d'], io_z1),
                      box(mbx0, mby0 + P['io_zone_d'], mbz0, mbx0 + P['mb_w'], mby0 + P['mb_d'], mb_top + P['mb_keepout_h'])]
    gpus = []
    for k in range(2):
        x0 = slot_cx[2*k] - pitch/2 + 0.3; x1 = slot_cx[2*k + 1] + pitch/2 - 0.3
        gpus.append(box(x0, card_y0, slot_top - 8, x1, card_y0 + P['gpu_len'], card_top))
        gpus.append(box(x0, card_y0 + 60, card_top, x1, card_y0 + 200, card_top + P['gpu_cable_clear']))
    c['gpus'] = gpus
    # Riser-Buchsen (Halteblech + Slot) unter den Karten; Splitter selbst steckt am Board (in dessen Freiraum)
    c['splitter'] = [box(slot_cx[2*k] - 10, riser_center_y() - P['riser_plate_l']/2, zf + P['riser_spacer_h'] + 0.01, slot_cx[2*k] + 10, riser_center_y() + P['riser_plate_l']/2, slot_top - 8)
                     for k in range(2)]
    c['psu'] = [box(psu_x0, psu_y0, psu_z0, psu_x1, psu_y1, psu_z1)]
    ga, gb = psu_strap_y - P['psu_strap_w']/2 - 0.5, psu_strap_y + P['psu_strap_w']/2 + 0.5   # Bügel quert den Luftraum
    c['psu_intake'] = [box(psu_x0 + 5, psu_y0 + 10, psu_z1 + 0.5, psu_x1 - 5, ga, psu_z1 + 30),
                       box(psu_x0 + 5, gb, psu_z1 + 0.5, psu_x1 - 5, psu_y1 - 10, psu_z1 + 30)]   # Luft über dem Netzteil-Lüfter
    c['hdds'] = [box(hdd_x0, hdd_y0, zf + z0, hdd_x1, hdd_y1, zf + z0 + hh) for z0 in (hdd_z0a, hdd_z0b)]
    c['fans'] = [box(fx - P['fan120']/2, fan_y0, fzc - P['fan120']/2, fx + P['fan120']/2, yi1, fzc + P['fan120']/2) for fx, fzc in P['fans_rear']]
    ro = P['rack_open']/2
    c['hand'] = [box(wall_tab_cx[sd] - 6, -P['handle_reach'] + P['handle_bar'] + 0.5, front_wall_tab_z[sd][0] + P['handle_foot']/2 + 0.5,
                     wall_tab_cx[sd] + 6, -0.5, front_wall_tab_z[sd][1] - P['handle_foot']/2 - 0.5) for sd in 'LR']
    ry = P['ear_plate_y'] + P['ear_plate_t'] + 0.01
    c['rack_rails'] = [box(W/2 - ro - 16, ry, 0, W/2 - ro, ry + 40, H + 1.8), box(W/2 + ro, ry, 0, W/2 + ro + 16, ry + 40, H + 1.8)]
    yr = P['ear_plate_y'] + P['ear_plate_t']
    rr = yr + 740.0                                     # hintere 19"-Schiene (Rail zu Rail 740)
    ys = yr + P['rear_slot_y']; xf = P['rear_slot_face']
    c['rack_rails'] += [box(W/2 - ro - 16, rr, 0, W/2 - ro, rr + 20, H + 1.8), box(W/2 + ro, rr, 0, W/2 + ro + 16, rr + 20, H + 1.8),
                        box(-xf - 20, ys - 15, 0, -xf - 0.01, ys + 15, H + 1.8), box(W + xf + 0.01, ys - 15, 0, W + xf + 20, ys + 15, H + 1.8)]
    c['rack_shelf'] = [box(-30, ft + 0.01, -P['lip_t'] - 3, W + 30, D, -P['lip_t'] - 0.01)]
    fx, fzc = P['fan92_pos']
    c['fans'].append(box(fx - P['fan92']/2, yi0, fzc - P['fan92']/2, fx + P['fan92']/2, yi0 + P['fan_t'], fzc + P['fan92']/2))
    return c

# ============================== SCAD-Ausgabe ==============================
def ser(prims, indent='    '):
    return "\n".join(indent + scad_prim(p) for p in prims)

def print_matrix(pt):
    """4x4-Matrix (Zeilen) Montage -> Druckorientierung (ohne Verschiebung)."""
    if pt.print_rot == 'front':  # Außenfläche y=min auf das Bett: z' = y, y' = -z
        return [[1,0,0],[0,0,-1],[0,1,0]]
    if pt.print_rot == 'rear':   # Außenfläche y=max auf das Bett: z' = -y, y' = z
        return [[1,0,0],[0,0,1],[0,-1,0]]
    if pt.print_rot == 'diag':   # stehend, 45° um Z gedreht (lange Teile diagonal aufs Bett)
        c = math.sqrt(0.5); return [[c,-c,0],[c,c,0],[0,0,1]]
    if pt.print_rot == 'side':   # auf der Seite liegend: z' = x, x' = -z
        return [[0,0,-1],[0,1,0],[1,0,0]]
    if pt.print_rot == 'side_r': # auf der anderen Seite liegend: z' = -x, x' = z
        return [[0,0,1],[0,1,0],[-1,0,0]]
    return [[1,0,0],[0,1,0],[0,0,1]]

def clip_boxes(clip):
    """Liste von Bereichen: Quader (x0,x1,y0,y1,z0,z1) oder ('yz', [(y,z),...]) = konvexes Polygon über ganz X."""
    if not clip: return None
    if isinstance(clip, tuple) and len(clip) == 2 and isinstance(clip[0], tuple):
        (x0, x1), (y0, y1) = clip; return [(x0, x1, y0, y1, -50, 400)]
    out = []
    for c in clip:
        if c[0] == 'yz':
            ys_ = [p[0] for p in c[1]]; zs_ = [p[1] for p in c[1]]
            out.append(('yz', c[1], (CLIP_X[0], CLIP_X[1], min(ys_), max(ys_), min(zs_), max(zs_))))
        elif c[0] == 'xy':      # ('xy', pts(x,y), (z0,z1))
            xs_ = [p[0] for p in c[1]]; ys_ = [p[1] for p in c[1]]
            out.append(('xy', c[1], (min(xs_), max(xs_), min(ys_), max(ys_), c[2][0], c[2][1]), c[2]))
        elif c[0] == 'xz':      # ('xz', pts(x,z), (y0,y1))
            xs_ = [p[0] for p in c[1]]; zs_ = [p[1] for p in c[1]]
            out.append(('xz', c[1], (min(xs_), max(xs_), c[2][0], c[2][1], min(zs_), max(zs_)), c[2]))
        else:
            out.append(c)
    return out
def _cb_box(c): return c[2] if c[0] in ('yz', 'xy', 'xz') else c

_tight_cache = {}
def part_region_bbox(pt):
    if getattr(pt, 'tight', False):
        if pt.name not in _tight_cache:
            # exakt: Vereinigung der Schnittmengen (Prim-Hüllquader ∩ Clip-Bereich)
            cbs = [_cb_box(c) for c in clip_boxes(pt.clip)]
            lo = [1e9]*3; hi = [-1e9]*3
            for p in pt.add:
                pb = prim_bbox(p)
                for c in cbs:
                    ix = (max(pb[0], c[0]), min(pb[3], c[1])); iy = (max(pb[1], c[2]), min(pb[4], c[3])); iz = (max(pb[2], c[4]), min(pb[5], c[5]))
                    if ix[0] < ix[1] and iy[0] < iy[1] and iz[0] < iz[1]:
                        for k, (u0, u1) in enumerate((ix, iy, iz)):
                            lo[k] = min(lo[k], u0); hi[k] = max(hi[k], u1)
            _tight_cache[pt.name] = (lo[0], lo[1], lo[2], hi[0], hi[1], hi[2])
        return _tight_cache[pt.name]
    bb = pt.bbox()
    cb = clip_boxes(getattr(pt, 'clip', None))
    if cb:
        bx = [_cb_box(c) for c in cb]
        ux0 = min(c[0] for c in bx); ux1 = max(c[1] for c in bx); uy0 = min(c[2] for c in bx); uy1 = max(c[3] for c in bx)
        uz0 = min(c[4] for c in bx); uz1 = max(c[5] for c in bx)
        bb = (max(bb[0], ux0), max(bb[1], uy0), max(bb[2], uz0), min(bb[3], ux1), min(bb[4], uy1), min(bb[5], uz1))
    return bb

def transformed_bbox(pt):
    bb = part_region_bbox(pt); R = print_matrix(pt)
    pts = [(x, y, z) for x in (bb[0], bb[3]) for y in (bb[1], bb[4]) for z in (bb[2], bb[5])]
    tp = [tuple(sum(R[i][j]*p[j] for j in range(3)) for i in range(3)) for p in pts]
    lo = [min(q[i] for q in tp) for i in range(3)]; hi = [max(q[i] for q in tp) for i in range(3)]
    return lo, hi

EAR_R, EAR_T = 12.5, 0.4      # Mausohren: Ø 25 mm, 2 Lagen
def mouse_ears(pt, lo, hi):
    """Positionen (Druckkoordinaten) für Mausohren an hohen Teilen: Wannenviertel (4 Ecken) und stehende Schienen (Enden)."""
    return []   # deaktiviert: Mausohren/Brim im Slicer hinzufügen
    dx, dy = hi[0] - lo[0], hi[1] - lo[1]
    if pt.name.startswith('tub_'):
        return [(0, 0), (dx, 0), (0, dy), (dx, dy)]
    if getattr(pt, 'ears', None) == 'rail':
        # Schiene steht: Führung liegt bei x = Mitte der Führung; Enden in y
        fxm = (flange_x[0] + flange_x[1])/2
        if pt.name.startswith('rail_r'): fxm = W - fxm
        ex = fxm - lo[0]
        return [(ex, 0), (ex, dy), (ex, dy/2)]
    return []

def write_scad(path):
    L = []
    L.append(HEADER)
    L.append("// === PARAMETER (Zusammenfassung – Änderungen bitte in nas_case_gen.py, dann neu erzeugen) ===")
    for k in ('W','D','H','wall','floor_t','front_t','rear_t','lid_t','split_x','split_y','gpu_slot_top_z','tab_above_slot','psu_d','hdd_cx'):
        L.append(f"// {k} = {P[k]}")
    L.append("/* [Ansicht] */")
    L.append("// Was angezeigt wird: Montageansicht oder ein einzelnes Druckteil")
    L.append('part = "assembly"; // [assembly, ' + ", ".join(p.name for p in PARTS) + ', check_components, clash_all]')
    L.append("// Deckel anzeigen (nur Montageansicht)")
    L.append("show_lid = false;")
    L.append("// Frontplatte anzeigen (nur Montageansicht)")
    L.append("show_front = true;")
    L.append("// Rackohren und Griffe anzeigen (nur Montageansicht)")
    L.append("show_ears = true;  // Schienen/Griffe in der Montageansicht")
    L.append("// Eingebaute Komponenten (Board, GPUs, Netzteil, HDDs, Lüfter) anzeigen")
    L.append("show_components = true;")
    L.append("/* [Hidden] */")
    L.append(f"bed = {P['bed']};")
    # Asserts für Kernkriterien
    L.append(f"// Akzeptanzkriterien (vom Generator berechnet)")
    L.append(f"card_top_with_cable = {card_top + P['gpu_cable_clear']:.2f}; lid_bottom = {Hw:.2f};")
    L.append('assert(card_top_with_cable < lid_bottom, "GPU + Stromstecker stoßen an den Deckel");')
    L.append(f"total_height = {H + 2*P['lip_t'] + P['lip_gap']:.2f}; assert(total_height <= 177.8 + 0.01, \"höher als 4HE\");")
    L.append(f"total_width = {W + 2*ear_w:.2f}; assert(abs(total_width - 482.6) < 0.5, \"19-Zoll-Breite\");")
    L.append(f"body_width = {W:.2f}; assert(body_width <= 449, \"passt nicht zwischen die Rackschienen\");")
    for pt in PARTS:
        lo, hi = transformed_bbox(pt)
        dx, dy, dz = hi[0]-lo[0], hi[1]-lo[1], hi[2]-lo[2]
        L.append(f'assert({max(dx,dy):.2f} <= bed && {dz:.2f} <= bed, "{pt.name} passt nicht auf das Druckbett");')
    L.append("")
    # Module
    for pt in PARTS:
        L.append(f"// {pt.desc}")
        L.append(f"module {pt.name}_asm() {{")
        cb = clip_boxes(getattr(pt, 'clip', None))
        if cb:
            L.append("  intersection() {")
            L.append("    union() {")
            for c in cb:
                if c[0] == 'yz':
                    L.append("      " + scad_prim(poly('x', c[1], CLIP_X[0], CLIP_X[1])))
                elif c[0] == 'xy':
                    L.append("      " + scad_prim(poly('z', c[1], c[3][0], c[3][1])))
                elif c[0] == 'xz':
                    L.append("      " + scad_prim(poly('y', c[1], c[3][0], c[3][1])))
                else:
                    (x0, x1, y0, y1, z0, z1) = c
                    L.append(f"      translate([{x0:.3f},{y0:.3f},{z0:.3f}]) cube([{x1-x0:.3f},{y1-y0:.3f},{z1-z0:.3f}]);")
            L.append("    }")
            L.append("    difference() {")
            L.append("      union() {"); L.append(ser(pt.add, '        ')); L.append("      }")
            L.append("      union() {"); L.append(ser(pt.sub, '        ')); L.append("      }")
            L.append("    }")
            L.append("  }")
        else:
            L.append("  difference() {")
            L.append("    union() {"); L.append(ser(pt.add, '      ')); L.append("    }")
            if pt.sub:
                L.append("    union() {"); L.append(ser(pt.sub, '      ')); L.append("    }")
            L.append("  }")
        L.append("}")
        lo, hi = transformed_bbox(pt)
        R = print_matrix(pt)
        m = [[R[0][0], R[0][1], R[0][2], -lo[0]], [R[1][0], R[1][1], R[1][2], -lo[1]], [R[2][0], R[2][1], R[2][2], -lo[2]], [0,0,0,1]]
        ears = mouse_ears(pt, lo, hi)
        if ears:
            L.append(f"module {pt.name}() {{  // Druckorientierung, auf Z=0, mit Mausohren gegen Warping (nach dem Druck abschneiden)")
            L.append(f"  multmatrix({json.dumps(m)}) {pt.name}_asm();")
            for (ex, ey) in ears:
                L.append(f"  translate([{ex:.2f},{ey:.2f},0]) cylinder(h={EAR_T}, r={EAR_R}, $fn=48);")
            L.append("}")
        else:
            L.append(f"module {pt.name}() {{ multmatrix({json.dumps(m)}) {pt.name}_asm(); }}  // Druckorientierung, auf Z=0")
        L.append("")
    # Komponenten
    comps = components()
    L.append("module components() {")
    colors = {'mainboard': 'green', 'gpus': 'gray', 'splitter': 'orange', 'psu': 'dimgray', 'hdds': 'silver', 'fans': 'black', 'rack_rails': 'purple', 'rack_shelf': 'purple', 'hand': 'pink', 'psu_intake': 'cyan'}
    for k, prims in comps.items():
        L.append(f'  color("{colors[k]}", 0.6) union() {{'); L.append(ser(prims, '    ')); L.append("  }")
    L.append("}")
    # Montageansicht
    L.append("module assembly() {")
    pal = {'tub': 'SteelBlue', 'front': 'SlateGray', 'rear': 'SlateGray', 'lid': 'LightSteelBlue'}
    for pt in PARTS:
        if getattr(pt, 'local', False): continue
        col = pal.get(pt.name.split('_')[0], 'Coral')
        cond = ''
        if pt.name.startswith('lid'): cond = 'if (show_lid) '
        elif pt.name.startswith('front'): cond = 'if (show_front) '
        elif pt.name.startswith('rail_') or pt.name.startswith('handle'): cond = 'if (show_ears) '
        L.append(f'  {cond}color("{col}") {pt.name}_asm();')
    for nm, R_, (tx, ty, tz) in splice_instances():
        m = [R_[0] + [tx], R_[1] + [ty], R_[2] + [tz], [0,0,0,1]]
        cond = 'if (show_lid) ' if (nm.startswith('bar_l') or nm == 'cross_lid') else ''
        L.append(f'  {cond}color("Gold") multmatrix({json.dumps(m)}) {nm}_asm();')
    L.append("  if (show_components) components();")
    L.append("}")
    # Kollisionsprüfung: Gehäuse vs. Komponenten (muss leer rendern)
    L.append("module clash_all() { intersection() { union() {")
    for pt in PARTS:
        if getattr(pt, 'local', False): continue
        L.append(f"  {pt.name}_asm();")
    L.append("  } components(); } }")
    # Auswahl
    L.append('if (part == "all" || part == "assembly") assembly();')
    L.append('if (part == "check_components") components();')
    L.append('if (part == "clash_all") clash_all();')
    for pt in PARTS:
        L.append(f'if (part == "{pt.name}") {pt.name}();')
    open(path, 'w').write("\n".join(L) + "\n")

HEADER = r"""// === DESCRIPTION ===
// printed-rack-nas: 3D-printed 19" 4U case for a home server / NAS.
// Generated by cad/nas_case_gen.py – do not edit this file, change the parameters there and re-run.
//
// Holds: mATX board (Minisforum BD795M, I/O to the front), 2 standing dual-slot GPUs on the right
// (PCIe x16 -> 2x x8 splitter on the board, 30 cm riser cables, slot brackets to the front),
// ATX PSU at the rear left (upside down, fan up), 2x 3.5" HDD in a top-loading cage at the rear right,
// fans: 2x 120 mm rear (exhaust), 1x 92 mm front (intake), all 15 mm low-profile.
//
// Rack mounting: no rack shelf needed. Each side has a printed rail (4 pieces, plugged together and
// screwed diagonally) from the front rack ear (4x M6) to a rear aluminium T-slot profile (2x M5 + slot nut).
// The case hangs on two oval dovetail tongues per rail over its full length, slides out to the front
// and is secured from the front only (4x M3 into the rack ears).
//
// Structure: floor and lid in quarters, side walls separate (all printed lying down), front in 2 and
// rear in 3 pieces; puzzle dovetails at every seam plus screwed seam bars, cross pieces and a centre column.
// Large flat areas carry a hexagon pattern (less material, less warping).
//
// Coordinates (assembly): X width (0 = left outer wall, seen from the front), Y depth (0 = front face),
// Z height (0 = underside). Every printable part is selected with "part" and already lies in its
// print orientation on Z=0.

// === PRINT SETTINGS ===
// Material: PETG. Layer height 0.2 mm. 4 walls, 15-20 % gyroid;
// load-bearing parts (rails, floor and wall parts): 6 walls, 40 % infill. No supports.
// Orientation: as exported (Z=0 = build plate). Fits a 256 x 256 mm bed (Bambu Lab A1).
"""

# ============================== Voxel-Check ==============================
def voxelize(prims_add, prims_sub, bbox, res, clip=None):
    import numpy as np
    x0, y0, z0, x1, y1, z1 = bbox
    nx, ny, nz = [max(1, int(math.ceil((b - a)/res))) for a, b in ((x0, x1), (y0, y1), (z0, z1))]
    xs = x0 + (np.arange(nx) + 0.5)*res; ys = y0 + (np.arange(ny) + 0.5)*res; zs = z0 + (np.arange(nz) + 0.5)*res
    G = np.zeros((nx, ny, nz), bool)
    def apply(p, val):
        bb = prim_bbox(p)
        ix = np.where((xs >= bb[0]) & (xs <= bb[3]))[0]; iy = np.where((ys >= bb[1]) & (ys <= bb[4]))[0]; iz = np.where((zs >= bb[2]) & (zs <= bb[5]))[0]
        if len(ix) == 0 or len(iy) == 0 or len(iz) == 0: return
        sl = (slice(ix[0], ix[-1] + 1), slice(iy[0], iy[-1] + 1), slice(iz[0], iz[-1] + 1))
        X, Y, Z = np.meshgrid(xs[sl[0]], ys[sl[1]], zs[sl[2]], indexing='ij')
        if p.kind == 'box': m = np.ones(X.shape, bool)
        elif p.kind == 'cone':
            cx, cy, z0, z1, r0, r1 = p.a
            rr = r0 + (r1 - r0)*(Z - z0)/(z1 - z0)
            m = (X - cx)**2 + (Y - cy)**2 <= rr*rr
        elif p.kind == 'xcone':
            cy, cz, x0, x1, r0, r1 = p.a
            rr = r0 + (r1 - r0)*(X - x0)/(x1 - x0)
            m = (Y - cy)**2 + (Z - cz)**2 <= rr*rr
        elif p.kind == 'acyl':
            p0, d, r, L = p.a
            DX, DY, DZ = X - p0[0], Y - p0[1], Z - p0[2]
            t = DX*d[0] + DY*d[1] + DZ*d[2]
            m = (t >= 0) & (t <= L) & (DX*DX + DY*DY + DZ*DZ - t*t <= r*r)
        elif p.kind == 'cyl':
            ax, a, b, r, t0, t1 = p.a
            U, V = {'z': (X, Y), 'x': (Y, Z), 'y': (X, Z)}[ax]
            m = (U - a)**2 + (V - b)**2 <= r*r
        else:
            ax, pts, t0, t1 = p.a
            U, V = {'x': (Y, Z), 'y': (X, Z), 'z': (X, Y)}[ax]
            pos = np.ones(U.shape, bool); neg = np.ones(U.shape, bool)
            for k in range(len(pts)):
                (px, py), (qx, qy) = pts[k], pts[(k + 1) % len(pts)]
                d = (qx - px)*(V - py) - (qy - py)*(U - px)
                pos &= d >= 0; neg &= d <= 0
            m = pos | neg
        if val: G[sl] |= m
        else:   G[sl] &= ~m
    for p in prims_add: apply(p, True)
    for p in prims_sub: apply(p, False)
    cb = clip_boxes(clip)
    if cb:
        M = np.zeros(G.shape, bool)
        def inpoly(U, V, pts):
            pos = np.ones(U.shape, bool); neg = np.ones(U.shape, bool)
            for k in range(len(pts)):
                (pu, pv), (qu, qv) = pts[k], pts[(k + 1) % len(pts)]
                d = (qu - pu)*(V - pv) - (qv - pv)*(U - pu)
                pos &= d >= 0; neg &= d <= 0
            return pos | neg
        for c in cb:
            if c[0] == 'xy':
                Xg, Yg = np.meshgrid(xs, ys, indexing='ij'); mz = (zs >= c[3][0]) & (zs <= c[3][1])
                M |= inpoly(Xg, Yg, c[1])[:, :, None] & mz[None, None, :]; continue
            if c[0] == 'xz':
                Xg, Zg = np.meshgrid(xs, zs, indexing='ij'); my = (ys >= c[3][0]) & (ys <= c[3][1])
                M |= inpoly(Xg, Zg, c[1])[:, None, :] & my[None, :, None]; continue
            if c[0] == 'yz':
                Yg, Zg = np.meshgrid(ys, zs, indexing='ij')
                pos = np.ones(Yg.shape, bool); neg = np.ones(Yg.shape, bool); pts = c[1]
                for k in range(len(pts)):
                    (py, pz), (qy, qz) = pts[k], pts[(k + 1) % len(pts)]
                    d = (qy - py)*(Zg - pz) - (qz - pz)*(Yg - py)
                    pos &= d >= 0; neg &= d <= 0
                M |= (pos | neg)[None, :, :]
                continue
            (cx0, cx1, cy0, cy1, cz0, cz1) = c
            mx = (xs >= cx0) & (xs <= cx1); my = (ys >= cy0) & (ys <= cy1); mz = (zs >= cz0) & (zs <= cz1)
            M |= mx[:, None, None] & my[None, :, None] & mz[None, None, :]
        G &= M
    return G

def run_checks(res=1.0, outdir='.'):
    import numpy as np
    bb_all = (-P['rear_slot_face'] - 12, -P['handle_reach'] - 2, -P['lip_t'] - 5, W + P['rear_slot_face'] + 12, P['ear_plate_y'] + P['ear_plate_t'] + P['rear_slot_y'] + 30, H + P['lip_t'] + 3)
    shape = None
    case = None; labels = None
    results = []
    # Teile in Montagelage voxeln
    owner = None
    for i, pt in enumerate(PARTS):
        if getattr(pt, 'local', False): continue
        g = voxelize(pt.add, pt.sub, bb_all, res, getattr(pt, 'clip', None))
        if case is None:
            case = np.zeros(g.shape, bool); owner = np.zeros(g.shape, np.int16)
        ov = case & g
        if ov.sum() > 0 and not (pt.name.startswith('tub') or pt.name.startswith('lid')):
            results.append(f"WARN Überlappung Teil {pt.name} mit anderem Teil: {int(ov.sum())} Voxel")
        case |= g; owner[g] = i + 1
    for nm, R, t in splice_instances():
        pt = [p for p in PARTS if p.name == nm][0]
        def ap(v): return tuple(sum(R[i][j]*v[j] for j in range(3)) + t[i] for i in range(3))
        axmap = {}
        for i, a in enumerate('xyz'):
            col = [R[0][i], R[1][i], R[2][i]]; axmap[a] = 'xyz'[[abs(c) for c in col].index(1)]
        def mv(p):
            if p.kind == 'box':
                a = ap(p.a[0:3]); b = ap(p.a[3:6]); return box(*a, *b)
            ax, a, b, r, t0, t1 = p.a
            others = [c for c in 'xyz' if c != ax]
            v0 = {ax: t0, others[0]: a, others[1]: b}; v1 = dict(v0); v1[ax] = t1
            p0 = ap((v0['x'], v0['y'], v0['z'])); p1 = ap((v1['x'], v1['y'], v1['z']))
            nax = axmap[ax]; no = [c for c in 'xyz' if c != nax]; idx = {'x': 0, 'y': 1, 'z': 2}
            return cyl(nax, p0[idx[no[0]]], p0[idx[no[1]]], r, p0[idx[nax]], p1[idx[nax]])
        g = voxelize([mv(p) for p in pt.add], [mv(p) for p in pt.sub if p.kind in ('box', 'cyl')], bb_all, res)
        ov = int((g & case).sum())
        if ov: results.append(f"WARN Verbinder {nm} bei {t} überlappt Gehäuse: {ov} Voxel")
        case |= g; owner[g] = 98 if (nm.startswith('bar_l') or nm == 'cross_lid') else 99
    comps = components()
    for k, prims in comps.items():
        g = voxelize(prims, [], bb_all, res)
        hit = g & case
        n = int(hit.sum())
        if n:
            ids = sorted(set(int(v) for v in owner[hit]))
            names = [PARTS[v - 1].name if v != 99 else 'splice' for v in ids]
            results.append(f"CLASH {k}: {n} Voxel mit {names}")
        else:
            results.append(f"ok   {k}: frei")
    # Komponenten untereinander
    keys = list(comps)
    gs = {k: voxelize(comps[k], [], bb_all, res) for k in keys}
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            n = int((gs[keys[i]] & gs[keys[j]]).sum())
            if n and not ({keys[i], keys[j]} == {'gpus', 'splitter'}):
                results.append(f"CLASH {keys[i]} <-> {keys[j]}: {n} Voxel")
    # Bauraum
    for pt in PARTS:
        lo, hi = transformed_bbox(pt)
        dims = [hi[i] - lo[i] for i in range(3)]
        ok = max(dims[0], dims[1]) <= P['bed'] and dims[2] <= P['bed']
        results.append(f"{'ok  ' if ok else 'FAIL'} Bett {pt.name:10s} {dims[0]:6.1f} x {dims[1]:6.1f} x {dims[2]:6.1f} mm  (x{pt.count})")
    return case, owner, gs, results

def render_iso(case, owner, comps_g, res, bb, fname, view='iso', hide_lid=True, title=''):
    import numpy as np
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    occ = case.copy()
    own = owner.copy()
    if hide_lid:
        for i, pt in enumerate(PARTS):
            if pt.name.startswith('lid'): occ[own == i + 1] = False
        occ[own == 98] = False
    colors = {}
    lab = np.zeros(occ.shape, np.int16); lab[occ] = own[occ]
    cid = 200
    comp_cols = {}
    for k, g in comps_g.items():
        m = g & ~occ
        lab[m] = cid; comp_cols[cid] = k; cid += 1
    filled = lab > 0
    # Oberflächen-Voxel
    pad = np.pad(filled, 1)
    surf = filled & ~(pad[2:, 1:-1, 1:-1] & pad[:-2, 1:-1, 1:-1] & pad[1:-1, 2:, 1:-1] & pad[1:-1, :-2, 1:-1] & pad[1:-1, 1:-1, 2:] & pad[1:-1, 1:-1, :-2])
    I, J, K = np.nonzero(surf)
    x = bb[0] + (I + 0.5)*res; y = bb[1] + (J + 0.5)*res; z = bb[2] + (K + 0.5)*res
    L = lab[I, J, K]
    if view == 'iso':     # Blick von vorne-rechts-oben
        az, el = math.radians(-35), math.radians(30)
        # Kamera: x nach rechts, y nach hinten, z hoch; Betrachter vorne (y<0)
        u = x*math.cos(az) + y*math.sin(az)*-1
        u = x*math.cos(az) - y*math.sin(az)
        dproj = x*math.sin(az) + y*math.cos(az)
        v = z*math.cos(el) + dproj*math.sin(el)
        depth = dproj*math.cos(el) - z*math.sin(el)
    elif view == 'iso_rear':
        az, el = math.radians(180 + 35), math.radians(30)
        u = x*math.cos(az) - y*math.sin(az)
        dproj = x*math.sin(az) + y*math.cos(az)
        v = z*math.cos(el) + dproj*math.sin(el)
        depth = dproj*math.cos(el) - z*math.sin(el)
    elif view == 'top':
        u, v, depth = x, -y, -z
    elif view == 'front':
        u, v, depth = x, z, y
    px = 1.0*res
    ui = ((u - u.min())/px).astype(int); vi = ((v - v.min())/px).astype(int)
    Wd, Ht = ui.max() + 1, vi.max() + 1
    order = np.argsort(-depth)   # weit -> nah, nah überschreibt
    img = np.ones((Ht, Wd, 3))
    zbuf = np.full((Ht, Wd), np.inf)
    base = {}
    pal = {'tub': (0.36, 0.55, 0.75), 'front': (0.55, 0.6, 0.65), 'rear': (0.55, 0.6, 0.65), 'lid': (0.75, 0.82, 0.9),
           'hdd': (0.95, 0.55, 0.3), 'gpu': (0.95, 0.75, 0.2), 'psu': (0.85, 0.4, 0.4), 'splice': (0.9, 0.85, 0.3),
           'mainboard': (0.2, 0.65, 0.3), 'gpus': (0.3, 0.3, 0.3), 'splitter': (0.9, 0.5, 0.1), 'psu_box': (0.25, 0.25, 0.25),
           'hdds': (0.7, 0.7, 0.75), 'fans': (0.1, 0.1, 0.1), 'rack_rails': (0.5, 0.2, 0.6), 'rack_shelf': (0.6, 0.5, 0.7), 'rack': (0.75, 0.45, 0.65)}
    def col(l):
        if l >= 200:
            k = comp_cols[l]; return pal.get(k if k != 'psu' else 'psu_box', (0.5, 0.5, 0.5))
        if l in (98, 99): return pal['splice']
        nm = PARTS[l - 1].name
        return pal.get(nm.split('_')[0], (0.8, 0.5, 0.5))
    cols = np.array([col(int(l)) for l in L])
    # Schattierung nach Tiefe
    dn = (depth - depth.min())/(depth.max() - depth.min() + 1e-9)
    shade = (1.0 - 0.45*dn)[:, None]
    cols = cols*shade
    vi = Ht - 1 - vi
    for idx in order:
        img[vi[idx], ui[idx]] = cols[idx]
    fig = plt.figure(figsize=(Wd/80, Ht/80), dpi=100)
    plt.imshow(img, interpolation='nearest'); plt.axis('off'); plt.title(title)
    plt.savefig(fname, bbox_inches='tight', dpi=100); plt.close()

if __name__ == '__main__':
    write_scad('nas_case.scad')
    open('parts.txt', 'w').write("\n".join(f"{p.name} {p.count}" for p in PARTS) + "\n")
    print('nas_case.scad geschrieben,', len(PARTS), 'Teile')
    print(f"z_tab={z_tab:.1f} card_top={card_top:.1f} gpu_open z=[{gpu_open_z0:.1f},{gpu_open_z1:.1f}] x=[{gpu_open_x0:.1f},{gpu_open_x1:.1f}] slots={['%.1f'%c for c in slot_cx]}")
    print(f"io x=[{io_x0:.1f},{io_x1:.1f}] z=[{io_z0:.1f},{io_z1:.1f}]  psu y=[{psu_y0:.1f},{psu_y1:.1f}] cage x=[{cage_x0:.1f},{cage_x1:.1f}] y=[{cage_y0:.1f},{cage_y1:.1f}] top={cage_top:.1f}")
    if '--check' in sys.argv:
        res = 1.0
        case, owner, gs, results = run_checks(res)
        print("\n".join(results))
        bb = (-P['rear_slot_face'] - 12, -P['handle_reach'] - 2, -P['lip_t'] - 5, W + P['rear_slot_face'] + 12, P['ear_plate_y'] + P['ear_plate_t'] + P['rear_slot_y'] + 30, H + P['lip_t'] + 3)
        disp = {k: v for k, v in gs.items() if k not in ('hand', 'psu_intake')}
        disp['mainboard'] = voxelize([box(mbx0, mby0, mbz0, mbx0 + P['mb_w'], mby0 + P['mb_d'], mb_top)], [], bb, res)
        gs = disp
        render_iso(case, owner, gs, res, bb, 'preview_iso.png', 'iso', True, 'Ansicht vorne rechts (Deckel ausgeblendet)')
        render_iso(case, owner, gs, res, bb, 'preview_iso_rear.png', 'iso_rear', True, 'Ansicht hinten (Deckel ausgeblendet)')
        render_iso(case, owner, gs, res, bb, 'preview_top.png', 'top', True, 'Draufsicht (vorne = oben)')
        render_iso(case, owner, {}, res, bb, 'preview_front.png', 'front', False, 'Frontansicht')
