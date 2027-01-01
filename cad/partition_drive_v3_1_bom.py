# Pinrose partition drive v3.1 - BOM, joint list, parts (EN + HE). Her clamp + rod end is the tie-bar pin (no arms).
# Prices are ROUGH ILS estimates (not quotes), 2027-01. Used by partition_drive_v3_1_fab_draw.py.
import partition_drive_v3_1_fab as W
RE = W.R8; D = RE['d']

JOINTS = [
    # id, between, fixed/moving, motion, type, part number, qty, why
    ('G1', 'panel - ceiling', 'FIXED (ground), existing', 'panel turns 50-130', 'existing soft ceiling pivot', 'existing - not changed', 5,
     'Panels keep hanging only from their own pivots; the drive adds ~2.8 kg and <=0.55 kN sideways per pivot (held-panel case).'),
    ('G2', 'crank axis - gearbox', 'FIXED (ground) axis', 'continuous 1 rpm', "gearbox's own output bearings", 'inside NMRV-P 040/075 (no extra bearing)', 1,
     'The NMRV075 output takes 7.4 kN radial; our rod pull is <=0.35 kN, so no pillow block is needed.'),
    ('G3', 'motor bracket - grid pipe', 'FIXED (ground), adjustable', 'none', '2 pipe clamps + M10 studs in +-70 slots', 'pipe clamp 48-53 mm, M10 nut', 2,
     'Pipe height is unknown (2620-2760): the slots let the bracket sit at the clamp-defined height.'),
    ('R1', 'her C-clamp - panel W edge', 'RIGID (moves with panel)', 'none', 'her stainless C-clamp, M10 screw + swivel pad', 'existing, 2 per panel (eyes 2540 / 2660)', 10,
     'Spine flat on the edge face, fixed flange on the N face, screw on the S face. Across the panel the load bears on a flange; along it, friction >= 1 kN.'),
    ('R2', 'rod end - clamp spine', 'RIGID (set once)', 'none', f'rod-end shank screwed into the spine + jam nut', f'spine hole re-tapped M{D}; DIN 439 M{D} thin nut; shank cut flush inside', 10,
     'Eye bore VERTICAL, eye centre 30.0 past the spine (gauge block), all 10 identical +-0.3 mm - that makes the parallelogram.'),
    ('J2', 'rod-end eye - bracket ear (the PIN)', 'MOVING spherical (2 per panel = hinge)', '+-40 deg about vertical + small tilt', 'ROD END, male RH, steel/steel, greasable',
     f'{RE["part"]} (d {D}, C0 {RE["C0"]} kN) + M{D}x35 8.8 + nylock + 2 spacer washers 16x10.5x2', 10,
     'Her idea: the ball is the pin. 2 eyes 120 apart on one vertical axis form a hinge, so the bar + tab cannot roll; the balls forgive pivot misalignment (tilt <= 12 deg).'),
    ('R3', 'eye bracket - tie bar', 'RIGID (slotted)', 'none', 'bolted, slots +-10 along the bar', 'M8x50 8.8 + nylock + washers 8.4x24', 10,
     'Slots take up the real pivot spacing; after setting at 90 deg they are locked.'),
    ('R4', 'tab - tie bar', 'RIGID', 'none', 'bolted', 'M10x35 8.8 + nylock', 4, 'Tab can be taken off for transport.'),
    ('J5', 'rod - tab tip (B)', 'MOVING spherical', '+-~40 deg + small tilt', 'ROD END, male, LEFT-hand', 'SKF SAL 10 E on M10x45 8.8', 1,
     'Rod carries axial force only; LH/RH pair = turnbuckle.'),
    ('J6', 'rod - crank pin (C)', 'MOVING spherical', 'full 360 deg per turn, 1 rpm', 'ROD END, male, RIGHT-hand', 'SKF SA 10 E on M10x45 8.8', 1,
     'Same as J5.'),
    ('J7', 'crank - gearbox shaft', 'SLIP joint (normally rigid)', 'slips only on overload', 'friction torque limiter', 'Tsubaki TL500-1 (47-210 N.m), bore 28 H7 + key 8x7', 1,
     'Overload slip: a held or blocked panel stops the crank at the set torque; the worm is self-locking.'),
]

# (item, spec, qty, supplier in Israel, approx ILS line total)
BOM = [
    ('Worm gearmotor, double stage', 'Motovario NMRV-P 040/075, i=1500, motor 56B4 0.09 kW 4-pole 230/400 V 3~ B14, plug-in output shaft dia 28 DOWN (~80 mm out), n2 0.93 rpm, M2 371 N.m',
     1, 'G.G. Yarom (Getter group, Motovario rep), gg.co.il; alt. same NMRV size from DBY Motors, Be\'er Ya\'akov, dbymotors.co.il, 050-8335566', 2800),
    ('Frequency inverter (VFD)', 'Inovance MD200S0.4B-INT, 1~230 V in, 3~230 V out, 0.4 kW; speed 30-54 Hz, current limit, soft start', 1,
     'G.G. Yarom (Inovance rep), gg.co.il', 750),
    ('Torque limiter (slip clutch)', 'Tsubaki TL500-1, 47-210 N.m, bore 28 H7 + keyway 8, crank plate = centre member', 1,
     'Tsubaki dealer / ask Technica J. Bokstein (bokstein.co.il); fallback AliExpress "TL500-1"', 700),
    ('Rod ends = the 10 PINS (J2)', f'{RE["part"]} (M{D} male RH, steel/steel, relubricate). Her own M8 rod ends: OK for a trial / spares', 10,
     'Technica J. Bokstein, Netanya, bokstein.co.il, 09-8850505 (SKF; stock item)', 650),
    ('Jam nuts for the pins', f'M{D} thin, DIN 439', 10, 'fastener shop', 20),
    ('Pin bolts + spacers', f'M{D}x35 8.8 + nylock + 2 hardened spacer washers OD 16 x 10.5 x 2 (touch the inner ring only)', 10, 'fastener shop', 40),
    ('Tap + drill for her clamps', 'HSS-Co drill 8.5 + M10 tap set (re-tap the 10 spine holes M8 -> M10); cutting oil', 1, 'tool shop', 60),
    ('Rod end for the rod, RH', 'SKF SA 10 E (M10 male right-hand)', 1, 'Technica J. Bokstein', 90),
    ('Rod end for the rod, LH', 'SKF SAL 10 E (M10 male LEFT-hand)', 1, 'Technica J. Bokstein', 90),
    ('Jam nuts for the rod', 'M10 thin (DIN 439) 1 x RH + 1 x LH', 2, 'Bokstein / fastener shop', 15),
    ('Bolts, eye brackets', 'M8x50 8.8 + nylock + 2 washers 8.4x24', 10, 'fastener shop', 30),
    ('Bolts, tab + rod ends', 'M10x35 (4) + M10x45 (2) 8.8 + nylock + washers', 6, 'fastener shop', 20),
    ('Pipe clamps', 'for dia 48 pipe, steel, M10 welded nut boss (no rubber lining)', 2, 'plumbing / HVAC supply', 60),
    ('Studs', 'M10x80 8.8 + 4 nuts + 2 washers 10.5x30', 2, 'fastener shop', 20),
    ('Safety sling', 'steel wire rope dia 4, 1 m + 2 rope clamps + thimble (motor to pipe)', 1, 'hardware store', 40),
    ('E-stop', 'red mushroom, twist release, 2 NC (Schneider XB5AS8444 or equiv.) in yellow box', 1, 'electrical wholesaler', 180),
    ('Key switch + contactor', 'key selector 2-pos + start button + contactor 9 A coil 230 V (no auto-restart)', 1, 'electrical wholesaler', 300),
    ('Enclosure + breaker', 'IP54 box for the VFD, MCB C6, glands, shielded motor cable 4x0.75 5 m', 1, 'electrical wholesaler', 350),
    ('Electrician', 'wiring, earthing, test of E-stop and key switch', 1, 'licensed electrician', 800),
    ('Metalwork M2-M7', 'steel S235 (crank S355), cut, weld, drill, primer + matte black (see part drawings). NO arms any more', 1, 'local metalworker', 2500),
]

BOM_HE = [
    ('מנוע גיר תולעת כפול', 'Motovario NMRV-P 040/075, יחס 1500, מנוע 0.09 קו"ט, 0.93 סל"ד, 371 N·m', 'ג\'י.ג\'י ירום (גטר) / DBY מוטורס'),
    ('ממיר תדר', 'Inovance MD200S0.4B, כניסה חד-פאזית 230V', 'ג\'י.ג\'י ירום'),
    ('מצמד החלקה', 'Tsubaki TL500-1, ‏47–210 N·m, קדח 28', 'ספק Tsubaki / בוקשטיין'),
    ('ראשי מוט = 10 הפינים', f'{RE["part"]}, הברגה M{D} ימנית. ראשי ה-M8 שלך טובים לניסיון / כרזרבה', 'טכניקה י. בוקשטיין, נתניה'),
    ('אומי נעילה לפינים', f'M{D} דקים (DIN 439)', 'חנות ברגים'),
    ('ברגי פין + שייבות מרווח', f'M{D}x35 ‏8.8 + אום נעילה + 2 שייבות 16x10.5x2', 'חנות ברגים'),
    ('מקדח + תברוג', 'מקדח קובלט 8.5 + תברוג M10, להרחבת חור הגב בקלמפים', 'חנות כלים'),
    ('ראש מוט ימני (מוט החיבור)', 'SKF SA 10 E', 'טכניקה י. בוקשטיין'),
    ('ראש מוט שמאלי (מוט החיבור)', 'SKF SAL 10 E', 'טכניקה י. בוקשטיין'),
    ('אומי נעילה למוט', 'M10 דקים, ימני + שמאלי', 'חנות ברגים'),
    ('ברגים לתושבות העין', 'M8x50 + אום נעילה', 'חנות ברגים'),
    ('ברגים לזיז ולראשי המוט', 'M10x35, M10x45', 'חנות ברגים'),
    ('חבקי צינור', 'לצינור 48, עם אום M10', 'אינסטלציה / מיזוג'),
    ('סטדים', 'M10x80 + אומים', 'חנות ברגים'),
    ('כבל ביטחון', 'כבל פלדה 4 מ"מ + תפסנים', 'חומרי בניין'),
    ('מפסק חירום', 'פטרייה אדומה, שחרור בסיבוב', 'סיטונאי חשמל'),
    ('מתג מפתח + מגען', 'ללא הפעלה חוזרת אוטומטית', 'סיטונאי חשמל'),
    ('ארגז + מאמ"ת + כבלים', 'IP54, C6, כבל מסוכך', 'סיטונאי חשמל'),
    ('חשמלאי', 'חיווט, הארקה, בדיקה', 'חשמלאי מוסמך'),
    ('עבודות מסגרות M2–M7', 'פלדה, ריתוך, קידוח, צבע שחור מט. בלי זרועות', 'מסגר מקומי'),
]

V3_TOTAL = 10000
REMOVED_FROM_V3 = [('M1 arm weldments x5 (clamp plate + 277 RHS arm + tip block), in metalwork', 1000),
                   ('bronze flanged bushings x10', 100), ('ISO 7379 shoulder screws x5', 75), ('PTFE + steel thrust washers x10', 40),
                   ('M10x30 clamp-plate bolts x10', 40), ('site jig for the arms', 0)]
ADDED_IN_V3_1 = [(f'{RE["part"]} rod ends x10', 650), (f'M{D} jam nuts x10', 20), (f'M{D}x35 bolts + spacers x10', 40), ('drill 8.5 + M10 tap', 60)]

PARTS = [
    # id, name, qty, material / section, main dims
    ('M1', 'HER CLAMP + ROD END (the pin) - prepared, not made', 10, f'her stainless C-clamp + {RE["part"]} + DIN 439 M{D}',
     f'spine hole re-tapped M{D}; eye centre 30.0 past the spine, bore vertical; shank cut flush inside the spine'),
    ('M2', 'EYE BRACKET weldment (saddle + back plate + 2 ears)', 5, 'saddle flat 100x8 (40 long), back plate 60x8 (107 tall), 2 ears flat 30x10 (77 long, R15 end)',
     f'ear holes dia {D + 0.5} coaxial, 120 apart (eyes 2540 / 2660), 62 E of the back plate = 90 E of the bar CL'),
    ('M3', 'TIE BAR', 1, 'RHS 40x20x2 S235, 3590 long', 'bracket pitch 960 / 810 / 810 / 810'),
    ('M4', 'TAB (drive triangle)', 1, '2 x RHS 30x20x2 + tip plate 100x80x8 + 2 base plates 80x50x8', 'tip 885 W of the tie bar, base 500'),
    ('M5', 'CRANK', 1, 'flat 50x10 S355, 352.5 +-0.2 c-c', 'centre member of the TL500-1'),
    ('M6', 'CONNECTING ROD', 1, 'tube 20x2 S235, 1092.5 long + 2 plugs dia 16x30 (M10 RH / M10 LH)', 'rod ends 1152.5 c-c, +-10 by turning the tube (3 mm/turn)'),
    ('M7', 'MOTOR BRACKET (hanger)', 1, 'plate 300x210x10 S235 + 2 slots 11x151 (+-70) + gussets 8 mm', 'gearbox axis 130 W of the pipe (unchanged from v3)'),
]
