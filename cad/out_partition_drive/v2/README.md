# Pinrose partition drive v2: clamp on the panel's vertical edge, whole mechanism on the dark side, 5 panels (concept, no print files)

Scripts: `cad/partition_drive_v2.py` (gap optimiser, geometry, cable travel, loads, crank-rocker; writes `_calc.json`) and `cad/partition_drive_v2_draw.py` (the PNGs).
Run with the CAD venv: `~/the_other_room/cad/.venv/bin/python cad/partition_drive_v2_draw.py`. Everything is parametric (panel count, swing, pin radius `PD_R`, motor position `PD_MOTOR_Y`, rod `PD_ROD_T`). The pivots come out of the gap optimiser for each option.
v1 (top-edge clamps, lit side) stays in `cad/out_partition_drive/` for reference.

| file | content |
|---|---|
| `01_top_view_50_90_130.png` | **recommended option**: 5 panels at 50° / 90° / 130°, clamps, arms, tie bar, tab, crank, motor, grids, first pulleys, tube, all gaps |
| `02_side_elevation.png` | elevation looking east from the dark side (panels at 90°, you see their west edges) + true-scale zoom of all heights |
| `03_detail_clamp_on_side.png` | her C-clamp on the vertical west edge: plan section, edge view (2 clamps + root plate), arm plan, tie bar |
| `04_motor_mount_dark_grid.png` | drive plan on the dark side (50/90/130), motor mount on the dark-grid pipe x 7.244, motor spec |
| `05_motion_and_loads.png` | angle and speed against time, load per panel |
| `06_options_gaps.png` | 4 layouts side by side with every gap: A 5 panels 50→130 (recommended), C layout3b 5 panels 40→130 (not safe), D 4 panels 40→130, F 4 moving + 1 parked |
| `07_cable_travel_and_motor_tables.png` | (b) object travel per cable (face / edge / arm-pin eye, 1:1 and 2:1) and (c) motor/crank per option |
| `08_compare_top_view_4_panels_40_130.png` | comparison: 4 panels at 40 / 85 / 130 with the same mechanism |

## English

### 1. Panel count and swing: recommendation = **5 panels, 50° → 130° (80°)**
Rule: every free gap ≥ 500 mm at every angle (panel-panel faces, panel 1 to the N wall, panel 5 to the X-pier) and the funnel tube (gap 1/2) ≥ 100 mm from every panel. Panel = 1000 + 13 mm edge profile per end, 105 thick. The line is 5196 mm (N wall → pier).

| option | swing | pivots y (mm from the N wall) | spacing | N wall | panel-panel | pier | tube | safe? |
|---|---|---|---|---|---|---|---|---|
| **A 5 panels (REC.)** | **50→130 (80°)** | −885, −1845, −2655, −3465, −4275 | 960, 810, 810, 810 | **515** | **515** | **516** | 100 | **yes** |
| B 5 panels, max | 49→131 (82°) | −881, −1854, −2662, −3471, −4280 | 972, 809, 809, 809 | 505 | 505 | 505 | 100 | yes (no margin) |
| C 5 panels, layout3b | 40→130 (90°) | −770, −2325, −3033, −3740, −4448 | 1555, 708, 708, 708 | 343 | 350 | 346 | 341 | **no** |
| D 4 panels | 40→130 (90°) | −1007, −2080, −3145, −4210 | 1074, 1065, 1065 | 580 | 580 | 581 | 100 | yes |
| E 4 panels, max | 35→145 (110°) | −955, −2076, −3140, −4205 | 1121, 1064, 1065 | 505 | 506 | 504 | 100 | yes |
| F 4 moving + 1 parked | 45→135 (90°) | parked −552 at 90°, moving −1510, −2530, −3392, −4255 | 1020, 863, 863 | 500 | 505 | 504 | 100 | yes |

- **Five panels at 40°→130° cannot be safe**: at 40° the five panels need ~5.7 m (with the tube gap and the pier corner), and the line is 5.2 m. Starting at **50°** keeps all five, with every gap ≥ 0.5 m and the tube passing. The **maximum safe swing for 5 is 49°→131° (82°)**. I recommend 50°→130° for a little margin. That is 10° less than 40°→130°, so objects travel ~10 % less.
- With **4 panels** the max safe swing is **35°→145° (110°)**, and 40°→130° has 580 mm gaps.
- **4 moving + panel 5 parked open** (option F): the parked panel hangs at 90° at y −552 (500 mm from the N wall, across the line). The 4 moving panels then get 45°→135° (90°). This is not better than A, so I don't recommend it.
- Moving the row toward the pier doesn't help: the optimiser already balances the wall and pier gaps. Narrowing only the end panels isn't possible with one parallelogram tie bar (all panels always share one angle). Bumpers at the wall don't fix a gap rule.
- 5-panel jobs as before: 1 lattice, 2 water (funnels; the tube passes through gap 1/2), 3 none, 4 bobs, 5 floor channels + arcs.

### 2. The clamp on the vertical edge (drawing 03)
- **2 of her C-clamps per panel on the WEST vertical edge**, stacked: clamp A at z 2640–2680, clamp B at z 2520–2560. The spine lies across the edge, 5 mm off the profile, pressed onto its 2 outer lips. The flanges are on both faces. 105 is inside her 99–123 range, so there is 18 mm of screw travel left and no packer is needed. **Nothing is on or over the top edge** (10 mm gap kept).
- The **west edge is always on the dark side** for any angle from 0° to 180°, so the clamps, arms and tie bar never cross into the lit space.
- Pad and flange: the pad centre is ~25 mm from the spine, so **a flat band of each face ~13–50 mm from the edge is needed**. The edge itself has the tongue/groove profile (photo 07). Please check this on a real panel.
- **Arm**: a 60 × 8 × 170 root plate bolted with M10 × 25 through **both clamps' fixed-flange M10 holes**, plus a 40 × 8 steel arm (on edge, z 2645–2685) welded on top. It runs along the face and out past the edge to a **Ø12 pin 750 mm from the axis** (237 mm past the edge, 61.5 mm off the centre plane). The M8 spine hole stays free. The panel still turns only on its existing centre pivot.
- **Lever**: pin radius 750. Over 50→130 the pins move x −535…−753 mm (west of the line), y ±~600. The tie bar stays **≥ 88 mm** from every panel. Each arm is ≥ 500 mm from the other panels, and the tie bar is 316 mm from the N wall, 504 mm from the pier and 508 mm (plan) from the dark-grid pipes. It is never over a panel and never under a pipe.

### 3. The whole mechanism on the dark side (drawings 01, 02, 04)
- **Tie bar**: aluminium slot profile 40 × 20, **3470 mm**, z 2617–2637, west of the panels. The 5 pin blocks slide to the spacing 960/810/810/810 and then lock.
- **Drive tab**: a rigid triangle bracket on the tie bar near panel 3, reaching **941 mm west** to the rod pin (z ~2578), ≥ 145 mm from the panels.
- **Crank-rocker**: crank **484**, rod **1284** (with the spring-overload link). The crank axis sits at **x −1411, y −2000** (local mm: x from the line, y from the N wall). Checked over a full turn: **exactly 50.0° → 130.0°**, 30 s each way at 1 rpm, time 50/50, transmission angle ≥ 45°, soft sinusoidal reversal, no switches, no programming. The crank and rod stay ≥ 390 mm from the panels.
- **Motor mount on the dark grid**: an 8 mm steel bracket plate on 2 Ø48 pipe clamps (scaffold half-couplers / U-bolts, 300 apart) on the **dark-grid pipe x 7.244**, west side. The worm gearbox hangs on it with the **shaft down**, and the crank runs under it (z 2555–2565), under the pipe. Nothing on the slab, nothing on the lit side.
- **Heights** (zoom in 02): slab 2860 · panel top 2850 · pipe 2692–2740 · arm 2645–2685 · clamp A 2640–2680 · lug 2637–2645 · tie bar 2617–2637 · rod 2568–2588 · crank 2555–2565 · clamp B 2520–2560 · root plate from 2515. **Nothing that moves is lower than 2515** (reach limit 2400).
- **Required layout change**: the dark-side cables must run **under** this band, so I lowered the dark pulley levels by 120 mm (lattice 2620→**2500**, funnel 2500→**2380**, bob 2380→**2260**; eyes 30 mm lower, on the west edge in the groove). The lit side is unchanged. The first pulleys (layout3b) are all far from the crank and tab.

### 4. (b) Object height change per cable (drawing 07, cm, whole swing)
Routes from layout3b (first pulleys from q3b.json). Lit objects rise and dark objects drop on 40→130, then swap back.

| cable | A 5 panels 50→130 (REC.) face 0.30 / **edge 0.53** / edge + 2:1 / pin 0.75 | D 4 panels 40→130 (90°) edge / 2:1 | E 4 panels 35→145 edge / 2:1 |
|---|---|---|---|
| lattice dark 1L | 37 / **66** / 133 / 95 | 74 / 148 | 84 / 168 |
| lattice lit 1R | 37 / **66** / 132 / 94* | 70 / 141 | 84 / 167 |
| funnel dark 2L | 36 / **65** / 130 / 93 | 73 / 145 | 81 / 163 |
| funnel lit 2R | 36 / **65** / 131 / 94* | 69 / 138 | 82 / 164 |
| bob dark 4L | 33 / **61** / 121 / 89 | 71 / 142 | 78 / 156 |
| bob lit 4R | 37 / **66** / 133 / 95* | 72 / 143 | 85 / 169 |

- **Best eye = the vertical edge (r ≈ 0.53)**: ~1.8× the old face eyes, it is simple, and it stays under the mechanism band. A pin eye (r 0.75) gives about +43 %, but it puts the cable into the moving steel band, and on the lit side (*) it would need a second arm on the east edge. I don't recommend it.
- **2:1 movable pulley**: doubles the travel (≈ 1.2–1.3 m with the edge eyes) and doubles the cable force.

### 5. (c) Loads, motor and crank (drawings 05, 07)
Load per cable = kg × g × |d(cable length)/dθ| (lattice 5 kg per cable assumed, funnel + water 2 kg, bob 2 kg). Panel 5 channel drag 40 N·m (estimate). Pivots 0.5 N·m each. The design torque is the **sum of the peaks**, with no credit for the lit/dark balance. The real running load is lower, because each lit/dark pair balances (net peak ~60 N·m).

| option | load N·m (sum of peaks) | crank / rod | dθ/dψ max | transmission min | crank N·m | motor rated ≥ (×2) | v1's 210 N·m motor? |
|---|---|---|---|---|---|---|---|
| **A 5 panels 50→130, 1:1 (REC.)** | **136** (net 60) | 484 / 1284 | 0.80 | **45°** | **136** | **280** | runs it with ×1.5 margin |
| A, 2:1 | 230 (net 78) | 484 / 1284 | 0.80 | 45° | 230 | 460 | no |
| B 5 panels 49→131, 1:1 | 136 | 494 / 1294 | 0.82 | 44° | 140 | 290 | ×1.5 |
| D 4 panels 40→130, 1:1 | 136 | 532 / 1332 | 0.93 | 40° | 158 | 320 | ×1.3 |
| D, 2:1 | 229 | 532 / 1332 | 0.93 | 40° | 267 | 540 | no |
| E 4 panels 35→145, 1:1 | 136 | 616 / 1416 | 1.23 | **31° (poor)** | 208 | 420 | ×1.0, no |
| E, 2:1 | 229 | 616 / 1416 | 1.23 | 31° | 352 | 710 | no |

- Edge eyes almost double the cable torque compared with v1's face eyes. The recommended option needs **136 N·m at the crank**. Choose a **24 V worm gearmotor, 1 rpm, ≥ 280 N·m rated** (e.g. NMRV 050/063 double worm, i ≈ 1:1500–3000, ~15 W out). The 210 N·m motor would work with a ×1.5 margin only.
- **Bigger swing** (110° with 4 panels): the crank-rocker still works, but the transmission angle drops to 31° (poor) and the crank torque rises ×1.5. **2:1**: doubles the cable torque → ≥ 460–540 N·m motor.
- Forces (recommended option, 1:1): arm tip 98 N → twist on the clamp pair 26 N·m (~180 N bearing). Tie bar ≤ 255 N (buckling > 6 kN). Rod ≤ 255 N. Existing ceiling pivot ~100 N sideways.
- Safety: panel edge average 24 mm/s, peak 43 mm/s. Panels never close (geometric limits 50° and 130°). Spring-overload link in the rod at 1.5 × the running force: ~380 N with my estimated loads (that is ~560 N at a held panel edge). Set it on site to 1.5 × the measured running force, which will probably be well below that because the lit and dark objects balance. Slip clutch on the crank as backup. Key switch + E-stop on the wall, dark side, N end, 1.2 m high.

### Open points
1. Is a flat band ~13–50 mm from the edge on both faces (for the pad and flange)?
2. Can the existing ceiling pivots take ~100 N sideways?
3. The dark-side cable pulleys must go 120 mm lower (≤ 2500), under the mechanism band.
4. The lattice weight and the panel-5 pencil drag need to be measured, then the spring link set.
5. Do you accept 50°→130° (80°) for 5 panels, or prefer 4 panels with 90°–110°?

## עברית

### 1. כמה לוחות ואיזו זווית: ההמלצה היא **5 לוחות, 50° → 130° (80°)**
- הכלל: לפחות 50 ס"מ פנויים בכל זווית (בין לוחות, מלוח 1 לקיר הצפוני, מלוח 5 לעמוד), והצינור של המשפכים לפחות 10 ס"מ מכל לוח.
- **5 לוחות ב-40°–130° לא יכולים להיות בטוחים**: ב-40° הם צריכים כ-5.7 מ', והקו הוא 5.2 מ'. אם מתחילים ב-**50°**, כל החמישה נשארים, כל המרווחים 51.5 ס"מ ומעלה, והצינור עובר. **המקסימום הבטוח ל-5 לוחות הוא 49°–131° (82°)**.
- צירים (מ"מ מהקיר הצפוני): ‎−885, −1845, −2655, −3465, −4275, כלומר מרווחים 960/810/810/810.
- עם 4 לוחות: 40°–130° עם מרווחים של 58 ס"מ, ומקסימום 35°–145° (110°). 4 שזזים + לוח חמישי חונה ב-90° (ב-‎−552) נותנים 45°–135°. זה לא עדיף על 5 לוחות.

### 2. הקלמפ על הקצה האנכי
- **2 קלמפים שלך על הקצה האנכי המערבי של כל לוח**, אחד מעל השני (z ‏2520–2680). הגב חוצה את הקצה ונלחץ על שתי השפתיים של הפרופיל, והכנפיים על שתי הפאות. **שום דבר לא נמצא על הקצה העליון או מעליו.**
- הקצה המערבי נמצא **תמיד בצד החשוך**, בכל זווית.
- צריך פס ישר בכל פאה, בערך 13–50 מ"מ מהקצה, בשביל הפלטה והכנף. כדאי לבדוק על לוח אמיתי.
- זרוע: פלטת בסיס מוברגת בחורי ה-M10 של שני הקלמפים, וזרוע 40×8 ממנה החוצה לפין Ø12, **750 מ"מ מהציר** (237 מ"מ מעבר לקצה). המוט המחבר נשאר לפחות 88 מ"מ מכל לוח.

### 3. כל המנגנון בצד החשוך
- מוט מחבר (פרופיל 40×20, אורך 3470) ממערב ללוחות. זיז קשיח 941 מ"מ מערבה, ארכובה 484 ומוט 1284. ציר המנוע ב-x ‎−1411, y ‎−2000. בדקתי סיבוב מלא: **בדיוק 50°–130°**, 30 שניות לכל כיוון, עצירה רכה, בלי מפסקים ובלי תכנות.
- המנוע תלוי על **צינור הגריד החשוך x 7.244**: פלטה על 2 חבקים, הציר כלפי מטה והארכובה מתחתיה. כלום לא נוגע בתקרה, וכלום לא נמצא בצד המואר.
- גבהים: כל מה שזז נמצא בין 2515 ל-2685. **צריך להוריד את הגלגלות של הכבלים בצד החשוך ב-12 ס"מ** (2500/2380/2260), כדי שהכבלים יעברו מתחת למנגנון.

### 4. כמה האובייקטים זזים (ס"מ, לכל הסיבוב)
- **עין על הקצה האנכי (r≈0.53)**: ב-5 לוחות 50°–130° התנועה היא **61–66 ס"מ**. עם גלגלת נעה 2:1 היא **121–133 ס"מ**. ב-4 לוחות 40°–130° התנועה היא 69–74 ס"מ, וב-110° היא 78–85 ס"מ.
- עין על הפין (r 0.75) נותנת עוד כ-40%, אבל הכבל נכנס לאזור המנגנון. לכן ההמלצה היא עין על הקצה.

### 5. מנוע
- **136 N·m בארכובה** בהנחות שלי. ההמלצה: מנוע תולע 24V, ‏1 סל"ד, **לפחות 280 N·m**. המנוע של 210 יעבוד, אבל רק עם מרווח ×1.5. עם 2:1 צריך 460 ומעלה. ב-110° זווית ההעברה יורדת ל-31°, וזה לא טוב.
- קצה הלוח נע בממוצע 24 מ"מ/ש', ובשיא 43. חוליית קפיץ במוט, מצמד החלקה, מפסק חירום ומתג מפתח בצד החשוך.

### לאישור
פס ישר ליד הקצה? האם הצירים הקיימים עומדים בכ-100 N לצד? להוריד את הגלגלות החשוכות ב-12 ס"מ? לשקול את הגריד וגרירת העיפרון? ו-50°–130° עם 5 לוחות, או 4 לוחות עם 90°–110°?
