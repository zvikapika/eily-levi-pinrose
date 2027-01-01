# Pinrose partition drive v3.1: her clamp + rod end as the pin, no arms (5 panels, 50° → 130°, dark side)

**`Pinrose_partition_drive_v3_1_FAB.pdf`** has all 12 sheets as one PDF. Each sheet is also a PNG. Dimensions are in mm, angles in degrees. Drawings only, no print files.
Scripts: `cad/partition_drive_v3_1_fab.py` re-parametrises the v3 model (`partition_drive_v3_fab.py` → v2), `cad/partition_drive_v3_1_bom.py` holds the BOM and joints, and `cad/partition_drive_v3_1_fab_draw.py` draws the sheets. All numbers are in `_calc_v3_1.json`.
Run it with `~/the_other_room/cad/.venv/bin/python cad/partition_drive_v3_1_fab_draw.py`. Set `PD_RE=M8` to recompute with her M8 rod ends.

| sheet | content |
|---|---|
| 01 | General arrangement, top view at 50° / 90° / 130° |
| 02 | Link table and joint table (fixed or moving, part number, reason) |
| 03 | Side elevation and heights; zoom A = section through the two eyes, the M2 bracket and the tie bar |
| 04 | **M1 = her clamp + rod end** ×10: preparation, the rod-end size check (M8/M10 × 1 or 2 per panel), why the bar can't sit right on the eyes |
| 05 | **M2 eye bracket** ×5 (replaces the arm, the pin plate and the bushings) and the M3 tie bar |
| 06 | M4 tab, M5 crank, M6 connecting rod, parts list |
| 07 | M7 motor bracket and pipe hangers (unchanged from v3) |
| 08 | Motor and torque check |
| 09 / 10 | BOM in EN / HE |
| 11 / 12 | Assembly, setting 50/130, R table, maintenance (EN / HE) |

## English

### Verdict: her idea works, with two conditions
1. **Two clamps with rod ends per panel, not one.** With one eye per panel, the 5 balls sit on one straight line. The tie bar and the 4.6 kg tab can roll about that line (30 N·m), so the tab would droop. With two eyes 120 apart on one vertical line, each panel forms a hinge and the bar can't roll. She already has 10 clamps, the same 2 per panel as in v3.
2. **The tie bar can't go straight over the eyes.** At 50° and 130° the panel's corner swings 15 mm past the eye line, so a bar on the eyes hits the panels (computed: collides). The bar runs **90 mm W of the eyes**, joined to each panel's two eyes by a small welded bracket (M2). It clears the panels by 55 mm.

What it saves compared with v3: the 5 arm weldments (clamp plate, 277 mm arm, tip block), the welding jig, the 10 bronze bushings, the reamed sleeves, the shoulder screws and the thrust washers. Each panel carries 2.8 kg of linkage instead of 3.5, and the crank is 352.5 instead of 485. The balls also absorb small misalignment of the ceiling pivots. **Cost:** about 9,500 ILS vs 10,000 (about −500). Using her own M8 rod ends for a trial saves another ~650.

### Geometry (sheets 1, 2, 4)
- **Pin (M1):** the eye centre is **548 from the pivot axis**: 513 half panel + 5 spine + 30 eye past the spine. It sits 12.5 S of the centre plane (spine hole at mid-throat). The fixed flange goes on the N face of all 10 clamps. The eyes are at **z 2540 and 2660** (clamp B bottom at 2520, an 80 spacer block, clamp A on top).
- **Rod ends:** **SKF SA 10 E** ×10 (M10 male, steel/steel, greasable, C0 18.3 kN, 12° tilt), bore **vertical**, with a thin DIN 439 jam nut. Her spine hole is **re-tapped M8 → M10** (drill 8.5, tap M10). The shank is **cut flush inside the spine**, because it would otherwise stick 13 mm into the throat and dent the panel edge.
- **Tie bar M3:** RHS 40×20×2, 3590, same pitch 960/810/810/810, 90 W of the eyes. It still translates only, so the panels stay parallel.
- **Tab M4:** the tip is **875 W** of the bar, with a 400 base (v3: 500, narrowed to clear the pin-4 bracket) and 898 diagonals.
- **Crank M5: 352.5**, **rod M6: 1152.5** c-c, same crank axis (x −1411, y −2000). Over a full turn the swing is **50.0° → 130.0°**. The transmission angle is 50° / 51° at the ends and **47° minimum** (≥ 45° required).
- **If the real half panel is not 513**, take the crank and rod from the R table on sheet 11 (R 535 → 344 / 1144 … R 561 → 360.5 / 1160.5).

### Forces and the rod-end size (sheet 4)
Panel torques are the same as v3, so the crank torque and the work are the same. The lever is 548 instead of 755, so **pin and tie-bar forces are ×1.38**: 126 N per panel running (v3 92) and 536 N on one held panel at the slip setting (v3 389). The connecting rod carries ≤ 341 N (v3 254). The crank torque is ≤ 128 N·m, a **safety factor of ×2.9** on the NMRV-P 040/075.
The eye is loaded sideways, so the shank bends over 24 mm (eye centre to the jam-nut face). The rod-end rating itself (C0 12.9 / 18.3 kN) is ≥ 24× the load, so the shank is the limit.

| option | shank at slip | static SF | fatigue SF | roll | OK |
|---|---|---|---|---|---|
| M8 ×1 / panel | 505 MPa | 0.7 | 0.42 | free | no |
| M8 ×2 / panel | 257 MPa | 1.4 | 0.84 | held | no (trial only) |
| M10 ×1 / panel | 241 MPa | 1.5 | 0.88 | free | no |
| **M10 ×2 / panel** | **123 MPa** | **2.9** | **1.76** | **held** | **yes** |

**Recommendation: M10, SKF SA 10 E, 2 per panel (10 pieces)**, from **Technica J. Bokstein**, Netanya (SKF, bokstein.co.il, 09-8850505). About 650 ILS, an estimate. Her M8 rod ends are fine for a trial or as spares.
**One clamp or two:** two (roll + bending). Each clamp holds ≥ 1 kN against pull-off (the max is 175 N). Across the panel the load bears on a flange. The edge twist from the two clamps is ≤ 6 N·m, which is negligible.

### Heights (sheet 3)
Eyes 2540 / 2660 · M2 bracket 2546.5–2653.5 · eye bolt heads 2527 (lowest at the panels) and 2673 (top) · tie bar 2564–2584 · saddle 2584–2592 · tab 2536–2556 · crank plane 2525–2535 (unchanged) · moving top 2673 → slab 187. The motor hanger on pipe x 7.244 is unchanged (±70 slots, pipe centre 2620–2760, crank 36 under the lowest pipe).

### Clearances over a full crank turn
Tie bar → panels 55 · tab → panels 50 · eye brackets → panels 20 (constant: the ear end is always 20 from the edge face) · ears → own jam nut 9 · rod / crank → panels 561 / 551 · clamp and rod end → other panels 430 · tie bar → N wall 442 / pier 459.

### Motor, VFD, slip clutch
Unchanged: NMRV-P 040/075 i 1500 0.09 kW, Inovance MD200S0.4B, Tsubaki TL500-1. **53.8 Hz gives 30 s per stroke**, and 36.0 Hz gives 44.8 s (edge peak ≤ 27 mm/s). Set the slip torque on site (≤ 166 N·m).

### Open points
1. The real half panel, pivot axis to edge face (513 assumed) → crank and rod from the R table.
2. Her clamp: spine hole position (mid-throat assumed), strip width (40 assumed), throat (130 assumed). A photo with a ruler is enough.
3. Which rod ends she has (M8? SA 8 E–type with a nipple, per photo 09).
4. As v3: pipe height, real loads, whether the existing pivots take ~2.8 kg and ≤ 0.55 kN sideways, and 2.7 cm/s as an average or a peak.

## עברית

**הרעיון שלך עובד**, בשני תנאים:
1. **שני קלמפים עם ראש מוט בכל לוח, לא אחד.** עם עין אחת בכל לוח, חמשת הכדורים נמצאים על קו ישר אחד, והמוט המחבר עם הזיז יכול להתגלגל סביבו, כך שהזיז ייפול. שתי עיניים, 120 מ"מ זו מעל זו, יוצרות ציר ומונעות את הגלגול. יש לך כבר 10 קלמפים.
2. **המוט המחבר לא יכול לעבור ישר על העיניים.** ב-50° וב-130° הפינה של הלוח עוברת 15 מ"מ מעבר לקו העיניים ופוגעת בו. לכן המוט עובר 90 מ"מ ממערב לעיניים ומתחבר לכל לוח בתושבת קטנה מרותכת (M2). המרווח ללוחות הוא 55 מ"מ.

**מה זה חוסך:** חמש הזרועות המרותכות והג'יג, 10 תותבי ברונזה וברגי הכתף. כל לוח נושא 2.8 ק"ג במקום 3.5, והכדורים סולחים על צירים בתקרה שלא מיושרים בדיוק. **העלות:** כ-9,500 ₪ במקום 10,000, כלומר בערך 500 ₪ פחות. עם ראשי ה-M8 שלך, לניסיון, זה עוד כ-650 ₪ פחות.

**מידות:** מרכז העין נמצא 548 מ"מ מהציר (‏513 + 5 עובי הגב + 30), בגבהים 2540 ו-2660. ארכובה **352.5** ומוט **1152.5** נותנים בדיוק **50°–130°**, עם זווית העברה מינימלית של 47°. המוט המחבר באורך 3590, בדיוק כמו קודם. הזיז מגיע 875 מ"מ מערבה. המנוע, ממיר התדר, מצמד ההחלקה ותושבת המנוע לא משתנים.

**כוחות:** המומנט והעבודה זהים. הכוחות בפינים גדלים פי 1.38, כי הזרוע היא 548 במקום 755. מקדם הביטחון של המנוע הוא ×2.9.

**ראש המוט:** אני ממליצה על **M10, SKF SA 10 E, שניים לכל לוח (10 יחידות)**, מ**טכניקה י. בוקשטיין** בנתניה, בערך 650 ₪. את החור בגב הקלמפ מרחיבים מ-M8 ל-M10 (מקדח 8.5 ותברוג). העין מכוונת אנכית ו-30 מ"מ מחוץ לגב, ונעולה באום. את הבורג חותכים בקו הפנימי של הגב כדי שלא ילחץ על קצה הלוח. ראשי ה-M8 שלך טובים לניסיון, אבל לא להתקנה קבועה: הצוואר מתכופף הצידה, ולכן חוזק ההתעייפות שלהם גבולי.

**שאלות פתוחות:** מה חצי הרוחב האמיתי של הלוח (513?), כי לפיו בוחרים ארכובה ומוט מהטבלה בגיליון 11. מה המידות של הקלמפ שלך (מיקום החור, רוחב, פתח)? תמונה עם סרגל מספיקה. ואיזה ראשי מוט יש לך?
