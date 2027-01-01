# Pinrose partition drive v3: fabrication package (5 panels, 50° → 130°, whole mechanism on the dark side)

**`Pinrose_partition_drive_v3_FAB.pdf`** has all 12 sheets as one PDF. Each sheet is also a PNG. Dimensions are in mm, angles in degrees. Drawings only, no print files.
Scripts: `cad/partition_drive_v3_fab.py` (geometry, joints, forces, motor check and clearances; it extends `partition_drive_v2.py`), `cad/partition_drive_v3_bom.py` (BOM and joint list) and `cad/partition_drive_v3_fab_draw.py` (sheets and PDF). All numbers are in `_calc_v3.json`.
Run it with `~/the_other_room/cad/.venv/bin/python cad/partition_drive_v3_fab_draw.py`.

| sheet | content |
|---|---|
| 01 | General arrangement, top view at 50° / 90° / 130°, with FIXED ground symbols and MOVING joints by type |
| 02 | Link table (lengths, hole-to-hole, angles at 50 / 90 / 130) and joint table (fixed or moving, bearing type, part number, reason) |
| 03 | Side elevation with every height set from her clamps; grid pipe range 2620–2760 with the ±70 hanger; clearances |
| 04 | M1 arm weldment ×5 (clamp-to-arm plate, arm, tip block) |
| 05 | M2 pin plate and joint J2 section ×5; M3 tie bar with its hole spacing |
| 06 | M4 tab, M5 crank, M6 connecting rod (turnbuckle adjustment) and the custom-part list |
| 07 | M7 motor bracket and pipe hangers (height adjustable), crank and torque-limiter stack, gearbox order text |
| 08 | Motor and torque check with the crank geometry (transmission angle, rod force, crank torque, safety factor, speed) |
| 09 / 10 | BOM in EN / HE, with Israeli suppliers and approximate prices |
| 11 / 12 | Assembly sequence, exact 50°/130° setting, rod adjustment, maintenance and safety checklist (EN / HE) |

## English

**Fixed inputs (unchanged):** pivots at x 8.525, y −885 / −1845 / −2655 / −3465 / −4275. Her stainless C-clamps, 2 per panel, grip the WEST vertical edge from the side (clamp A at 2640–2680, clamp B at 2520–2560). Nothing goes on or over the top edge, and the 10 mm gap stays empty. Everything is on the dark side. The only part hung from the metal grid is the motor bracket, on pipe x 7.244.

### Geometry (exact)
- **Arm M1 ×5:** the pin is **750.0** along the panel from the pivot axis (237 past the edge) and **85.5** off the panel centre plane, so the effective lever is 754.9 at 6.5°. RHS 40×20×2 welded on an 8 mm clamp plate, bolted with M10 through both clamps' fixed-flange holes.
- **Tie bar M3:** RHS 40×20×2, **3590** long. Pin pitch **960 / 810 / 810 / 810** (= the pivot pitch). The pins sit 50 E of the bar. The bar translates and never turns, so it is a parallelogram and all 5 panels stay parallel.
- **Tab M4:** the tip B is **932** W of the bar, on a 500 base with 965 diagonals (30° included angle).
- **Crank M5: 485.0** c-c. **Rod M6: 1285.0** c-c. Crank axis at x −1411, y −2000 (130 W of the grid pipe). Over a full turn the swing is **50.0° → 130.0°**, 30 s each way at 1 rpm, with soft stops at both dead points. There are no switches and no programming.
- **Transmission angle:** 50° at the 50° and 130° ends, 76° at mid-stroke, minimum **45°** (good ≥ 40°).
- **Angles** at 50 / 90 / 130 for every link are on sheet 2. The arm/tie-bar angle equals the panel angle. The rod bearing is −173.5° at both ends and 172.7° / −144.0° at 90° (opening / closing).

### Fixed pivots and moving joints, and why each choice (sheet 2)
| id | joint | type | part number |
|---|---|---|---|
| G1 ×5 | panel – ceiling | FIXED, existing soft pivot | unchanged |
| G2 | crank axis | FIXED, the gearbox's own output bearings | inside NMRV-P 040/075; the 7.4 kN radial rating covers our ≤ 0.3 kN, so no pillow block |
| G3 ×2 | bracket – pipe | FIXED, height adjustable | Ø48 pipe clamps with M10 boss, M10 studs in ±70 slots |
| J2 ×5 | arm tip – tie bar | **MOVING revolute, PLAIN bearing** | 2× sintered-bronze flanged bushing 10×14×10 fl 18×2 + shoulder screw ISO 7379 Ø10×30 M8 + PTFE washer |
| J5 | rod – tab tip B | **MOVING spherical, rod end LH** | SKF **SAL 10 E** (or SALKAC 10 M) |
| J6 | rod – crank pin C | **MOVING spherical, rod end RH** | SKF **SA 10 E** (or SAKAC 10 M) |
| J7 | crank – gearbox shaft | **SLIP joint** | Tsubaki **TL500-1** (47–210 N·m), bore 28 H7 |
| R1, R3, R4 | clamp/arm, pin plate/bar, tab/bar | rigid, bolted | M10 / M8 8.8 + nylock |

Why J2 is a plain bushing and not a 608ZZ or F688: the joint only oscillates ±40° at about 0.05 Hz. Rolling bearings fret and brinell in short-arc oscillation, while oil-impregnated bronze is the standard choice there and needs no grease. The two bushings 20 apart form a hinge that keeps the tie bar from rolling, so the 0.93 m tab stays level (with a spherical GE10 it would droop). The rod ends carry axial force only, take 12° of tilt, and as an RH + LH pair they make a turnbuckle.

### Heights (sheet 3), all set from the clamps, not from the pipe
Slab 2860 · panel top 2850 (gap empty) · clamp plate 2515–2685 · arm 2600–2620 · J2 stack 2563–2599 · pin plate 2584–2592 · tie bar 2564–2584 · tab 2536–2564 · rod axis 2541.5 (2526–2557) · crank 2525–2535 · torque-limiter hub ≥ 2512 · gearbox 2595–2715 beside the pipe.
**The pipe height is unknown (centre 2620–2760):** the bracket hangs on 2 pipe clamps with M10 studs in **±70 mm vertical slots**, plus ±20 E-W on the stud nuts. In the worst case (pipe centre 2620) the crank and rod still pass **36 mm** under the pipe. The tab crosses under pipes in plan with ≥ 32 mm.

### Clearances over a full crank turn (computed)
Tie bar → panels 123 · pin plates → panels 193 · tab → panels 153 · rod / crank → panels 471 / 461 · arm → other panels 462 · tie bar → N wall 237 / pier 515 · arms → pipes (plan) 506 · motor and bracket → panels 826 · moving steel top → slab 175 · lowest moving part (2512) → dark cables (≤ 2500) 12.

### Motor (sheets 7, 8)
- **Chosen: Motovario NMRV-P 040/075 double worm, i = 1500, motor 56B4 0.09 kW, 230/400 V 3~.** It gives **0.93 rpm and 371 N·m** and is self-locking. Supplier: **G.G. Yarom** (Getter group, Motovario and Inovance rep, gg.co.il). The same NMRV size is available from **DBY Motors** (Be'er Ya'akov, dbymotors.co.il, 050-8335566). About 2,800 ILS, an estimate; ask for a quote.
- **Drive: Inovance MD200S0.4B-INT** inverter, 1~230 V in / 3~230 V out. 50 Hz gives 32 s per stroke, **54 Hz gives 30 s**, and **34 Hz gives 48 s** (edge peak ≤ 27 mm/s). Set accel/decel 2 s, a current limit, terminal start, and no auto-restart.
- **No chain, belt or coupling is needed.** The crank sits on the Ø28 output shaft through the **Tsubaki TL500-1 torque limiter** (the crank plate is its centre member).
- **Torque recheck:** the design load (sum of peaks) of 136.2 N·m at the panels gives a rod force ≤ 254 N and a crank torque ≤ **136 N·m** (the torque goes to 0 at the ends). The expected net torque is 50 N·m. **Safety factor ×2.7** on the design load and ×7.4 on the expected load. Output power is 13 W.
- **Safety:** set the slip torque on site to 1.3–1.5 × the measured running torque (about 60–180 N·m). The E-stop (red mushroom, 2 NC) drops the contactor and the RUN input, and only key switch + start restarts it. It goes on the wall on the dark side, N end, at 1.2 m. A DC fallback (NMRV030/063 with a 24 V 90 W motor, Mean Well LRS-150-24 and a PWM controller with current limit) is on sheet 8. I prefer the AC set.
- **Speed note:** 30 s per stroke averages 24 mm/s at the panel edge, but the crank-rocker peaks at 43 mm/s mid-stroke. If 2.7 cm/s is meant as a peak, run 34 Hz (48 s per stroke).

### BOM (sheet 9): total about 10,000 ILS (estimates, not quotes)
Gearmotor 2,800 · VFD 750 · TL500-1 700 · rod ends 2 × 90 · bushings, shoulder screws, washers, bolts, pipe clamps, studs, sling about 440 · E-stop, key switch, contactor, enclosure, cables 830 · electrician 800 · metalwork M1–M7 (S235 steel, primer and matte black) about 3,500.

### Assembly and adjustment (sheet 11, short)
1. Weld the 5 arms on one jig, and ream the J2 sleeves 14 H7 after welding.
2. Fit the clamps and arms, set all panels at exactly 90°, then **drill the tie-bar holes on site** through the slot middles.
3. Hang the bracket so the crank plane is at 2525–2535.
4. Set the rod to 1285.0 and turn the crank by hand through 2 full turns.
5. **Rod:** 1 turn = 3.0 mm and moves both ends about +0.3°. **Crank:** 0.2° of swing per mm (trim holes at 470 / 500 give −3° / +3°).
6. Check the floor marks: at 50° the W edge end is 393 W and 330 N of the pivot; at 130° it is 393 W and 330 S.
7. Set the slip torque (+¼ turn past no-slip) and paint-mark it.

Maintenance: weekly E-stop test; monthly check of the nut paint marks and oil on the rod ends; every 6 months check the J2 play and the pipe clamps and do a slip test.

### Open points
1. Pipe height at x 7.244, y −2.00. If the pipe centre is below 2620, I will lower the crank plane.
2. The position of the M10 hole in her clamp's fixed flange (I assumed 25 from the edge). The clamp plate gets match-drilled to it.
3. The real loads (lattice weight, panel-5 pencil drag). The torque limiter is set on site from them.
4. Can each existing soft pivot take about 3.5 kg extra and ≤ 0.3 kN sideways?
5. Is 2.7 cm/s an average or a peak limit? (30 s vs 48 s per stroke.)
6. Prices are estimates. Please get quotes from G.G. Yarom / DBY / Bokstein.

## עברית

הכנתי את חבילת הייצור המלאה של מנגנון הסיבוב: 12 גיליונות בקובץ PDF אחד, וכל גיליון גם כ-PNG. הכול במ"מ ובמעלות, ואין קובצי הדפסה.

**מה נשאר קבוע:** הקלמפים שלך תופסים את הקצה האנכי המערבי **מהצד**, שניים לכל לוח (‏2520–2680). שום דבר לא נוגע בקצה העליון, והרווח של 10 מ"מ נשאר ריק. כל המנגנון בצד החשוך, והחלק היחיד שתלוי על צינורות הגריד הוא תושבת המנוע, על הצינור x 7.244.

### מידות מדויקות
- **זרוע (×5):** הפין נמצא 750.0 מ"מ מהציר לאורך הלוח (237 מ"מ מעבר לקצה) ו-85.5 מ"מ מהמישור האמצעי של הלוח. הזרוע היא פרופיל 40×20×2 מרותך על פלטה של 8 מ"מ, שמוברגת ב-M10 דרך שני הקלמפים.
- **מוט מחבר:** פרופיל 40×20×2 באורך 3590. המרחקים בין החורים הם 960/810/810/810, בדיוק כמו בין הצירים. המוט רק זז ולא מסתובב, ולכן כל הלוחות נשארים מקבילים.
- **זיז:** הקצה שלו 932 מ"מ ממערב למוט. **ארכובה 485.0**, **מוט חיבור 1285.0**. בדקתי סיבוב מלא: התנועה היא **50.0°–130.0°**, 30 שניות לכל כיוון, עם עצירה רכה בשני הקצוות, בלי מפסקים ובלי תכנות. זווית ההעברה המינימלית היא 45°.

### צירים קבועים ומפרקים נעים
- **קבועים:** הצירים הקיימים בתקרה (G1), ציר הגיר (G2, המיסבים של הגיר עצמו מספיקים, אין צורך בפילובלוק), וחבקי הצינור (G3, עם כיוון גובה).
- **נעים:** בקצה כל זרוע יש ציר עם **2 תותבי ברונזה עם צווארון** (10×14×10) ובורג כתף (J2). בחרתי תותבים ולא מיסב כדורי, כי המפרק רק מתנדנד ±40° לאט, ובתנועה כזו מיסבים כדוריים נשחקים. הברונזה לא צריכה גריז, ושני התותבים מחזיקים את המוט ישר כך שהזיז לא צונח.
- **ראשי מוט:** **SKF SA 10 E** (ימני) ו-**SAL 10 E** (שמאלי) בשני קצות מוט החיבור. יחד הם עובדים כמו טנדר לכיוון האורך.
- **מצמד החלקה Tsubaki TL500-1** על ציר הגיר: אם מישהו מחזיק לוח, המנגנון מחליק ולא דוחף.

### גבהים (גיליון 3)
כל הגבהים נקבעים מהקלמפים שלך, לא מהצינור. הגובה של הצינור לא ידוע (‏2620–2760), ולכן תושבת המנוע תלויה על 2 חבקים עם חריצים של **‎±70 מ"מ**. גם במקרה הגרוע ביותר, הארכובה עוברת 36 מ"מ מתחת לצינור. מה שזז נמצא בין 2512 ל-2685, והכבלים בצד החשוך נשארים מתחת ל-2500.

### מנוע
- אני ממליצה על **Motovario NMRV-P 040/075, יחס 1500, מנוע 0.09 קו"ט**: ‏0.93 סל"ד ו-**371 N·m**, עם ממיר תדר **Inovance MD200S0.4B**. את שניהם מוכרת **ג'י.ג'י ירום (גטר)**, ואותו גודל של גיר יש גם ב-**DBY מוטורס** בבאר יעקב.
- מקדם הביטחון הוא **×2.7** על העומס המחמיר (‏136 N·m בארכובה) ו-×7.4 על העומס הצפוי. לא צריך שרשרת, רצועה או מצמד.
- ממיר התדר: ב-54 הרץ התנועה היא 30 שניות לכיוון, וב-34 הרץ היא 48 שניות. ב-48 שניות קצה הלוח לא עובר 2.7 ס"מ/ש' גם בשיא. ב-30 שניות הממוצע הוא 2.4 והשיא 4.3.
- מפסק חירום ומתג מפתח על הקיר בצד החשוך, בקצה הצפוני, בגובה 1.2 מ'. אין הפעלה חוזרת אוטומטית.

### רשימת רכש (גיליונות 9–10)
בערך **10,000 ₪** בסך הכול. אלה הערכות ולא הצעות מחיר, ומתוכן כ-3,500 ₪ לעבודות המסגר.

### הרכבה וכיוון (גיליונות 11–12)
1. מרתכים את 5 הזרועות על אותו ג'יג.
2. מעמידים את כל הלוחות ב-90°, ורק אז קודחים באתר את חורי המוט המחבר.
3. את הקצוות 50° ו-130° מכוונים לפי סימנים על הרצפה: ב-50° הקצה המערבי נמצא 393 מ"מ ממערב לציר ו-330 מ"מ צפונה, וב-130° הוא 330 מ"מ דרומה.
4. סיבוב אחד של מוט החיבור מזיז את שני הקצוות בכ-0.3°. את טווח התנועה משנים בחורי הכיוון בארכובה.

### שאלות פתוחות
1. מה הגובה של הצינור?
2. איפה בדיוק חור ה-M10 בקלמפ שלך?
3. מה המשקלים האמיתיים?
4. האם הצירים הקיימים יעמדו בתוספת של כ-3.5 ק"ג לכל לוח?
5. האם 2.7 ס"מ/ש' הוא ממוצע או שיא?
