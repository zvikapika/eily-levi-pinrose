# Pinrose partition drive v3 - BOM, joint list, texts (EN + HE). Prices are ROUGH ILS estimates (not quotes), 2027-01.
# Used by partition_drive_v3_fab_draw.py (PNG/PDF) and to write README tables.

JOINTS = [
    # id, between, fixed/moving, motion, type, part number, qty, why
    ('G1', 'panel - ceiling', 'FIXED (ground), existing', 'panel turns 50-130', 'existing soft ceiling pivot', 'existing - not changed', 5,
     'Panels keep hanging only from their own pivots; the drive adds ~3.5 kg and <=0.3 kN sideways per pivot.'),
    ('G2', 'crank axis - gearbox', 'FIXED (ground) axis', 'continuous 1 rpm', "gearbox's own output bearings", 'inside NMRV-P 040/075 (no extra bearing)', 1,
     'The NMRV075 output takes 7.4 kN radial; our rod pull is <=0.3 kN, so no pillow block is needed.'),
    ('G3', 'motor bracket - grid pipe', 'FIXED (ground), adjustable', 'none', '2 pipe clamps + M10 studs in +-70 slots', 'pipe clamp 48-53 mm, M10 nut', 2,
     'Pipe height is unknown (2620-2760): the slots let the bracket sit at the clamp-defined height.'),
    ('R1', 'clamps - clamp plate - arm', 'RIGID (moves with panel)', 'none', 'bolted', 'M10x30 8.8 + nylock + 2 washers', 10,
     "Through the M10 hole of each of her clamps' fixed flange; 2 bolts 120 apart stop the arm turning."),
    ('J2', 'arm tip - tie bar (pin plate)', 'MOVING revolute, vertical axis', '+-40 deg oscillation (80 total)', 'PLAIN: 2 flanged sintered-bronze bushings + shoulder screw',
     'bushing 10x14x10 flange 18x2 (ISO 2795 F) x2; ISO 7379 10x30-M8 12.9; PTFE washer 10.5x20x3', 5,
     'Slow +-40 deg swing = oscillation: ball bearings fret/brinell there, oil bronze does not, no grease. Two bushings 20 apart give the roll stiffness that holds the tab level.'),
    ('R3', 'pin plate - tie bar', 'RIGID (slotted)', 'none', 'bolted, slots +-10 along the bar', 'M8x50 8.8 + nylock + washers 8.4x24', 10,
     'Slots take up the real pivot spacing; after setting at 90 deg they are locked (or pinned).'),
    ('R4', 'tab - tie bar', 'RIGID', 'none', 'bolted', 'M10x35 8.8 + nylock', 4, 'Tab can be taken off for transport.'),
    ('J5', 'rod - tab tip (B)', 'MOVING spherical', '+-~40 deg + small tilt', 'ROD END, male, LEFT-hand', 'SKF SAL 10 E (alt. maintenance-free SALKAC 10 M) on M10x45 8.8', 1,
     'Rod carries axial force only; 12 deg tilt absorbs the 4 mm height step and sag; LH/RH pair = turnbuckle.'),
    ('J6', 'rod - crank pin (C)', 'MOVING spherical', 'full 360 deg per turn, 1 rpm', 'ROD END, male, RIGHT-hand', 'SKF SA 10 E (alt. SAKAC 10 M) on M10x45 8.8', 1,
     'Same as J5; 1 rpm and <=0.3 kN is a tiny pv for a greased steel/steel rod end.'),
    ('J7', 'crank - gearbox shaft', 'SLIP joint (normally rigid)', 'slips only on overload', 'friction torque limiter', 'Tsubaki TL500-1 (47-210 N.m), bore 28 H7 + key 8x7', 1,
     'Overload slip: a held or blocked panel stops the crank at the set torque; the worm is self-locking.'),
]

# (item, spec, qty, supplier in Israel, approx ILS each-line total)
BOM = [
    ('Worm gearmotor, double stage', 'Motovario NMRV-P 040/075, i=1500, motor 56B4 0.09 kW 4-pole 230/400 V 3~ B14, plug-in output shaft dia 28 DOWN (~80 mm out), n2 0.93 rpm, M2 371 N.m',
     1, 'G.G. Yarom (Getter group, Motovario rep), gg.co.il; alt. same NMRV size from DBY Motors, Be\'er Ya\'akov, dbymotors.co.il, 050-8335566', 2800),
    ('Frequency inverter (VFD)', 'Inovance MD200S0.4B-INT, 1~230 V in, 3~230 V out, 0.4 kW; speed 30-54 Hz, current limit, soft start', 1,
     'G.G. Yarom (Inovance rep), gg.co.il', 750),
    ('Torque limiter (slip clutch)', 'Tsubaki TL500-1, 47-210 N.m, bore 28 H7 + keyway 8, crank plate = centre member', 1,
     'Tsubaki dealer / ask Technica J. Bokstein (bokstein.co.il); fallback AliExpress "TL500-1"', 700),
    ('Rod end, RH', 'SKF SA 10 E (M10 male right-hand, d 10)', 1, 'Technica J. Bokstein, Netanya, bokstein.co.il, 09-8850505', 90),
    ('Rod end, LH', 'SKF SAL 10 E (M10 male LEFT-hand)', 1, 'Technica J. Bokstein', 90),
    ('Jam nuts', 'M10 thin (DIN 439) 1 x RH + 1 x LH', 2, 'Bokstein / fastener shop', 15),
    ('Flanged bronze bushing', 'sintered bronze 10x14x10, flange 18x2 (ISO 2795 F)', 10, 'bearing shop (Bokstein) / fastener shop', 100),
    ('Shoulder screw', 'ISO 7379 dia 10 f9 x 30, M8, 12.9', 5, 'fastener shop / AliExpress', 75),
    ('Thrust washers', 'PTFE 10.5x20x3 (5) + steel 10.5x20x2 (5)', 10, 'plastics shop / fastener shop', 40),
    ('Bolts, clamp plates', 'M10x30 8.8 + nylock + 2 washers', 10, 'fastener shop', 40),
    ('Bolts, pin plates', 'M8x50 8.8 + nylock + 2 washers 8.4x24', 10, 'fastener shop', 30),
    ('Bolts, tab + rod ends', 'M10x35 (4) + M10x45 (2) 8.8 + nylock + washers', 6, 'fastener shop', 20),
    ('Pipe clamps', 'for dia 48 pipe, steel, M10 welded nut boss (no rubber lining)', 2, 'plumbing / HVAC supply', 60),
    ('Studs', 'M10x80 8.8 + 4 nuts + 2 washers 10.5x30', 2, 'fastener shop', 20),
    ('Safety sling', 'steel wire rope dia 4, 1 m + 2 rope clamps + thimble (motor to pipe)', 1, 'hardware store', 40),
    ('E-stop', 'red mushroom, twist release, 2 NC (Schneider XB5AS8444 or equiv.) in yellow box', 1, 'electrical wholesaler', 180),
    ('Key switch + contactor', 'key selector 2-pos + start button + contactor 9 A coil 230 V (no auto-restart)', 1, 'electrical wholesaler', 300),
    ('Enclosure + breaker', 'IP54 box for the VFD, MCB C6, glands, shielded motor cable 4x0.75 5 m', 1, 'electrical wholesaler', 350),
    ('Electrician', 'wiring, earthing, test of E-stop and key switch', 1, 'licensed electrician', 800),
    ('Metalwork M1-M7', 'steel S235 (crank S355), cut, weld, drill, primer + matte black (see part drawings)', 1, 'local metalworker', 3500),
]

BOM_HE = [
    ('מנוע גיר תולעת כפול', 'Motovario NMRV-P 040/075, יחס 1500, מנוע 0.09 קו"ט, 0.93 סל"ד, 371 N·m', 'ג\'י.ג\'י ירום (גטר) / DBY מוטורס'),
    ('ממיר תדר', 'Inovance MD200S0.4B, כניסה חד-פאזית 230V', 'ג\'י.ג\'י ירום'),
    ('מצמד החלקה', 'Tsubaki TL500-1, ‏47–210 N·m, קדח 28', 'ספק Tsubaki / בוקשטיין'),
    ('ראש מוט ימני', 'SKF SA 10 E', 'טכניקה י. בוקשטיין, נתניה'),
    ('ראש מוט שמאלי', 'SKF SAL 10 E', 'טכניקה י. בוקשטיין'),
    ('אומי נעילה', 'M10 דקים, ימני + שמאלי', 'חנות ברגים'),
    ('תותבי ברונזה עם צווארון', '10x14x10, צווארון 18x2', 'חנות מיסבים'),
    ('בורג כתף', 'ISO 7379 קוטר 10 x 30, הברגה M8', 'חנות ברגים'),
    ('שייבות', 'טפלון 10.5x20x3 + פלדה', 'חנות פלסטיק / ברגים'),
    ('ברגים ללוחיות הקלמפ', 'M10x30 + אום נעילה', 'חנות ברגים'),
    ('ברגים ללוחיות הפין', 'M8x50 + אום נעילה', 'חנות ברגים'),
    ('ברגים לזיז ולראשי המוט', 'M10x35, M10x45', 'חנות ברגים'),
    ('חבקי צינור', 'לצינור 48, עם אום M10', 'אינסטלציה / מיזוג'),
    ('סטדים', 'M10x80 + אומים', 'חנות ברגים'),
    ('כבל ביטחון', 'כבל פלדה 4 מ"מ + תפסנים', 'חומרי בניין'),
    ('מפסק חירום', 'פטרייה אדומה, שחרור בסיבוב', 'סיטונאי חשמל'),
    ('מתג מפתח + מגען', 'ללא הפעלה חוזרת אוטומטית', 'סיטונאי חשמל'),
    ('ארגז + מאמ"ת + כבלים', 'IP54, C6, כבל מסוכך', 'סיטונאי חשמל'),
    ('חשמלאי', 'חיווט, הארקה, בדיקה', 'חשמלאי מוסמך'),
    ('עבודות מסגרות M1–M7', 'פלדה, ריתוך, קידוח, צבע שחור מט', 'מסגר מקומי'),
]

PARTS = [
    # id, name, qty, material / section, main dims
    ('M1', 'ARM weldment (clamp plate + arm + tip block)', 5, 'flat 100x8 S235 (plate, 170 long) + RHS 40x20x2 S235 (277 long) + flat bar 40x20 (50 long)', 'pin 750 from the panel axis, 85.5 off the centre plane'),
    ('M2', 'PIN PLATE with bushing sleeve', 5, 'flat 100x8 (90 long) S235 + tube 22x4 (20 long), bore 14 H7 after welding', '2 slots 9x29 (+-10)'),
    ('M3', 'TIE BAR', 1, 'RHS 40x20x2 S235, 3590 long', 'pin pitch 960 / 810 / 810 / 810'),
    ('M4', 'TAB (drive triangle)', 1, '2 x RHS 30x20x2 (965 c-c) + tip plate 100x80x8 + 2 base plates 80x60x8', 'tip 932 W of the tie bar, base 500'),
    ('M5', 'CRANK', 1, 'flat 50x10 S355, 485.0 +-0.2 c-c', 'centre member of the TL500-1'),
    ('M6', 'CONNECTING ROD', 1, 'tube 20x2 S235, 1225 long + 2 plugs dia 16x30 (M10 RH / M10 LH)', 'rod ends 1285 c-c, +-10 by turning the tube (3 mm/turn)'),
    ('M7', 'MOTOR BRACKET (hanger)', 1, 'plate 300x210x10 S235 + 2 slots 11x151 (+-70) + gussets 8 mm', 'gearbox axis 130 W of the pipe'),
]
