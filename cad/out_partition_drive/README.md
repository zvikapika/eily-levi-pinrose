# Pinrose partition drive: one motor turns all 5 panels 40° → 130° → 40° (concept, no print files)

Scripts: `cad/partition_drive.py` (geometry and calculations, writes `_calc.json`) and `cad/partition_drive_draw.py` (the 5 PNGs).
Run them with the CAD venv: `~/the_other_room/cad/.venv/bin/python cad/partition_drive_draw.py`.
The pivot spacing is a parameter: set `PD_PITCH=1.130` (metres) and `PD_PIV1=-0.555` (pivot 1, metres from the N wall), then re-run. Every number below is recomputed.

| file | content |
|---|---|
| `01_top_view_40_85_130.png` | plan at 40° / 85° / 130°: panels, clamps, arms, tie bar, drive bracket, crank, motor, grids, pulley hangers |
| `02_side_elevation.png` | elevation from the lit side and a true-scale zoom of the top band (all heights) |
| `03_detail_clamp_arm.png` | section through her C-clamp, plan of one panel top (2 clamps + arm + pin), the slotted tie bar |
| `04_motor_mount.png` | drive corner plan (40/85/130), motor mount elevation, motor spec |
| `05_motion_and_loads.png` | angle and speed against time, load per panel |

## English

### Inputs used
- 5 panels, 1000 × 105 mm (artist). Each hangs from its **existing soft ceiling pivot at the panel centre**, which already carries the weight and fixes the axis. Panel top 2850, ceiling 2860 (≤ 10 mm gap). Nothing at the floor.
- The pivot spacing is a **parameter**. Drawn at **1130 mm** (layout3b) with pivot 1 at **555 mm** from the N wall. That is 50 mm further south than layout3b's 505, needed so the tie-bar end clears the N wall at 130° (28 mm). The GLB V7 spacing was 1039 (pivots also at the panel centre).
- Ceiling grids: Ø48 pipes at z 2723 (top 2747), 10–20 cm under the slab. There are two separate grids; the nearest pipes are **1281 mm W** and **1381 mm E** of the partition line. Nothing runs over the line.
- Motion: 40° ↔ 130° to the partition line, **90° in 30 s each way, soft mechanical reversal, no programming**.
- Her clamp (data sheet): stainless C, 5 mm bar, 40 wide, flanges 50, opening 130, **clamping range 99–123**, M10 screw with lock nut and countersunk swivel pad, M8 hole mid-spine, M10 hole in the fixed flange.

### The mechanism
1. **Per panel, 2 of her C-clamps on the top edge**, at 150 and 450 mm from the axis on the same half of the panel (clear of the existing central hanger). The spine lies on the top edge (z 2850–2855, 5 mm still free under the slab) and the flanges grip both faces. A 105 panel is inside the 99–123 range: 18 mm of screw travel left, **no packer needed**. Throat: the pad centre sits ~25 mm under the edge, so the **top ~45 mm of both faces must be flat frame** (no rib or chamfer under the pad or flange). Please check this on the real top rail.
2. **Arm**: 40 × 8 steel flat, standing on edge (z 2805–2845) against the clamps' fixed flanges, bolted through **their M10 flange holes** (M10 × 25). It runs along the panel face and out past the panel end to a **Ø12 pin 700 mm from the axis** (61.5 mm off the panel centre plane). The pin sits in a 60 × 40 × 8 lug welded under the arm tip (z 2797–2805). Round the arm tips R20.
3. **One tie bar** joins the 5 pins: **aluminium slot profile 40 × 20 (slot 8), 4580 long**, at z 2777–2797. Each pin sits in a pin block held by 2 × M6 T-nuts, so the blocks **slide to any pivot spacing** and then lock. The arms and tie bar form a parallelogram, so **all panels always have the same angle**. The tie bar runs entirely **beside the panels, on the lit (east) side**. Each pin moves on a 700 mm circle: x +497…+703 mm from the line, y ±497 mm. The tie bar stays **≥ 50 mm outside every panel at every angle**, 658 mm from the outer-grid pipe, and never passes over a panel. That is why it fits although only 10 mm is free above the panels.
4. **Drive: crank-rocker (four-bar), no switches, no programming.** A rigid L-bracket at the tie bar's south end carries a drive tab 600 mm east of pin 5 (brace back to the tie bar 400 mm north). A gear motor in the open lit space south of panel 5 turns a **497 mm crank** (40 × 10 flat) continuously one way. A **997 mm rod** connects it to the tab. Motor axis: **x +1097, y −6072 mm** (1482 mm from pivot 5). The crank disc stays 479 mm from the column/foyer wall and 855 mm from the nearest outer-grid pipe. Checked over a full crank turn, the panels swing **exactly 40.0° → 130.0°**, with 50/50 time and a sinusoidal soft stop at both ends. The geometry itself sets the limits.
5. **Heights** (zoom in 02): slab 2860 · clamp spine 2850–2855 · panel top 2850 · arm 2805–2845 · pin lug 2797–2805 · tie bar 2777–2797 · rod 2767–2775 · crank 2757–2765 · motor plate 2747–2755 · grid pipe top 2747 · motor bottom ~2420.
6. **Motor mount**: 400 × 250 × 8 plate hung from the slab on 2 drop legs (M10 anchors). If she prefers the grid, a Unistrut from the outer grid's diagonal pipe with 2 Ø48 swivel couplers and drop rods works. The motor stays outside every panel sweep, more than 2.4 m up.

### Loads and torque
Peak torque at each panel from the cables (virtual work: torque = weight × g × |d(cable length)/dθ|). Geometry is from the render layout: eye 0.30 m along the face at z 2.25, first pulley at z 2.52–2.60. My assumptions (from her figures):

| panel | load (each of the 2 cables) | peak torque | per kg |
|---|---|---|---|
| 1 | lattice lift, **5 kg** (assumed "a few kg") | 26.4 N·m | 5.3 N·m/kg |
| 2 | funnel + ~1 L water, **2 kg** | 8.0 N·m | 4.0 N·m/kg |
| 4 | brass bob 2.4×, **2 kg** | 4.2 N·m | 2.1 N·m/kg |
| 5 | 2 × 3 m channels dragging a pencil (μ 0.5, est.) | 40.1 N·m | – |
| all | existing pivots | 2.5 N·m | – |

The sum is **81 N·m** at the panels. Peak crank leverage dθ/dψ = 1.04 and the linkage is ~80 % efficient, so the crank needs **104 N·m peak**. Motor: **24 V DC with a self-locking worm reducer, 1 rpm output, ≥ 210 N·m rated** (×2 margin), ~11 W out. Example: a 24 V 60–120 W brushed motor on a double-worm gearbox (NMRV 030/050 class, i ≈ 1:1500–1:3000), Ø20–25 keyed shaft. At 1 rpm one turn = 60 s = 90° in 30 s each way.
Other forces: tie bar max 164 N push/pull (buckling > 5 kN). Rod max 189 N. Arm tip 81 N → clamps 149 N (outer) / 68 N (inner). Existing ceiling pivot ~81 N sideways.
**The cable loads pass easily.** The biggest single load is my guess for panel 5's channel drag; measure it.

### Parts list (per installation)
- 10 × her C-clamp (2 per panel) + 10 × M10 × 25 A2 bolts with nuts and washers.
- 5 × arm, steel flat 40 × 8 × ~620, 2 × Ø10.5 holes at 150 / 450 from the axis, tip lug 60 × 40 × 8 with a Ø12 hole, tips R20, painted white.
- 1 × tie bar, aluminium slot profile 40 × 20 slot 8, 4580 long, end caps. 5 × pin blocks (40 × 60 × 10 alu, 2 × M6 T-nut) + 5 × M12 shoulder bolt Ø12 × 16 with nyloc (or Ø12 pin + E-clip) + PTFE washers.
- 1 × drive L-bracket at the S end (40 × 20 profile or 30 × 8 flat, 600 E + 400 brace) with the drive pin.
- 1 × crank 40 × 10 × 560 flat, 497 c-c, with a clamp hub for the motor shaft **through a slip clutch** (friction torque limiter Ø20–25 bore).
- 1 × rod Ø20 × 2 tube, 997 c-c, M12 rod ends both ends, **with a spring-overload link** (preloaded both ways, ~280 N, 30 mm travel) and a **quick-release pin** at the tab.
- 1 × gear motor (above) + plate 400 × 250 × 8 + 2 drop legs (40 × 40 × 4 angle) + 4 × M10 slab anchors.
- 24 V PSU (≥ 5 A) + ON/OFF key switch + mushroom E-stop + optional PWM speed knob.

### Safety
- **Panels never close.** The crank-rocker cannot go past 40° or 130°, whatever the motor does. At 40° the faces of neighbouring panels are still **621 mm apart (≥ 0.5 m ✓)**.
- **Slow.** Panel edge average 27 mm/s, peak 56 mm/s.
- **Force limit at the panels, not only at the motor.** Close to 40° and 130° a crank-rocker multiplies force, so a slip clutch at the motor alone does not limit the push on a held panel. The main limit is therefore a **spring-overload link in the rod**, set to ~1.5 × the running rod force (~280 N with the estimated loads). That gives ~390 N at a panel edge if someone holds one panel, and less once the real (probably smaller) loads are measured. Set it just above what the real installation needs to run smoothly. The slip clutch is the backup.
- **Nothing moving within reach.** Arms, tie bar, rod and crank are all at 2.75–2.85 m and the motor bottom is at ~2.42 m. Round the arm tips, cap the tie-bar ends.
- **E-stop + key switch** on the wall at the N end of the partition, inner side, ~1.2 m high, cutting the 24 V supply. The worm then holds the panels. To free a panel by hand, pull the quick-release pin at the tab.
- **Gap rule ≥ 0.5 m, NOT met at the ends with this layout.** At 40°/130° panel 1 comes within **128 mm of the N wall**, and panel 5 swings 306 mm past the line end, next to the column (layout3b reports its pier clearance as 0). The layout has to fix this: fewer/narrower panels, shorter spacing at the ends, or a fixed guard. The linkage itself has no pinch points within reach.

### Option B (for comparison): DC gearmotor + 2 limit switches + reversing relay
Also no programming: a latching DPDT relay flips the motor at each end switch. It is simpler to describe, and the motor can sit on any arm. But the reversal is a stop-and-go (soft only with an extra ramp module), the switches wear and need adjusting, and a failed switch drives past the end (hard stops needed). **I recommend A (crank-rocker)**: soft reversal built in, the ends cannot be overrun, and it is just on/off.

### Open points / to confirm
1. "Each door end": I read it as the **top end on the pivot axis**. The panels already turn on their own ceiling pivots, so the clamps carry the **arm**, not a bearing, and the M8 spine hole stays free. Should the pivot be at the panel's vertical edge instead (door-hinge style)?
2. Is the top ~45 mm of both faces flat frame, so the clamp pad and flange can bear on it?
3. Can the existing ceiling pivots take ~80 N sideways?
4. Pivot row: 1130 spacing, pivot 1 at **555** from the N wall (+50 mm vs layout3b), plus the end-gap problem above.
5. Move the 3 planned pulley hangers at x 9.05 (y −0.96 / −2.16 / −3.19) east to x ≥ 9.32: they sit inside the tie-bar band.
6. Lattice weight and the panel-5 pencil drag: measure them, then set the spring link.
7. May we drill the slab for the motor (2–4 × M10), or must it hang from the grid?

## עברית

### מה יש כאן
מנגנון אחד שמסובב את כל 5 הלוחות יחד, מ-40° ל-130° ובחזרה: 90° ב-30 שניות לכל כיוון, עם עצירה רכה ומכנית בשני הקצוות, בלי תכנות. הקבצים: מבט על ב-40/85/130, חזית עם זום גבהים, פרט קלמפ + זרוע + מוט, תושבת מנוע, גרף תנועה ועומסים.

### הנחות
- לוחות 1000 × 105 מ"מ, תלויים על **הצירים הקיימים בתקרה** במרכז הלוח (הם נושאים את המשקל וקובעים את הציר). המרווח לתקרה עד 10 מ"מ, ואין שום דבר ברצפה.
- המרווח בין הצירים הוא **פרמטר**. בשרטוט 1130 מ"מ, וציר 1 ב-555 מ"מ מהקיר הצפוני: 50 מ"מ דרומה יותר מ-layout3b, כדי שקצה המוט המחבר לא ייגע בקיר ב-130°.
- הגרידים: צינורות Ø48 בגובה 2723, שני גרידים נפרדים, הקרובים ביותר 1281 מ"מ ממערב ו-1381 מ"מ ממזרח לקו. אין צינור מעל הקו.

### המנגנון
1. **2 קלמפים שלה על הקצה העליון של כל לוח**, ב-150 וב-450 מ"מ מהציר (רחוק מהתלייה הקיימת). הגב על הקצה העליון (נשארים 5 מ"מ פנויים לתקרה), והכנפיים על שתי הפאות. לוח 105 נמצא בטווח 99–123 של הקלמפ, **בלי מילוי**. צריך שבערך 45 מ"מ עליונים בשתי הפאות יהיו משטח ישר.
2. **זרוע** פלדה 40 × 8 על הצד, מוברגת בחורי ה-M10 שבכנפי הקלמפים. היא רצה לאורך פאת הלוח ויוצאת מעבר לקצה הלוח לפין Ø12, **700 מ"מ מהציר**.
3. **מוט מחבר אחד**: פרופיל אלומיניום 40 × 20 עם חריץ, אורך 4580, בגובה 2777–2797. בלוקי הפינים מחליקים בחריץ לכל מרווח צירים. הזרועות והמוט יוצרים מקבילית, ולכן **כל הלוחות תמיד באותה זווית**. המוט רץ כולו **לצד הלוחות, בצד המואר**, לפחות 50 מ"מ מכל לוח בכל זווית, ולעולם לא מעל לוח.
4. **הנעה: ארכובה-נדנדה**. מנוע הילוכים מסתובב כל הזמן לאותו כיוון, ארכובה 497 מ"מ ומוט 997 מ"מ לזיז בקצה הדרומי של המוט המחבר. המנוע נמצא בחלל המואר, דרומית ללוח 5 (x +1097, y −6072). בדקתי סיבוב מלא: הלוחות נעים **בדיוק 40.0°–130.0°**, והגאומטריה עצמה עוצרת ומחזירה, ברכות.
5. **גבהים**: תקרה 2860 · גב קלמפ 2850–2855 · ראש לוח 2850 · זרוע 2805–2845 · מוט מחבר 2777–2797 · מוט הנעה 2767 · ארכובה 2757 · פלטת מנוע 2747 · ראש צינור גריד 2747 · תחתית מנוע ~2420.

### עומסים ומנוע
משפך + מים 2 ק"ג, משקולת 2 ק"ג, גריד 5 ק"ג (הנחה), ותעלות לוח 5 שגוררות עיפרון (הערכה, הכי גדול). סך הכול **81 N·m** בלוחות, ו-**104 N·m** בארכובה. מנוע: **24V DC עם תיבת תולע נועלת, 1 סל"ד, לפחות 210 N·m**. העומסים של הכבלים עוברים בקלות.

### בטיחות
- הלוחות **לעולם לא נסגרים** (40°–130° גאומטרית). בין לוח ללוח נשארים לפחות **621 מ"מ** ✓.
- איטי: קצה הלוח נע בממוצע 27 מ"מ/ש', ובשיא 56.
- **הגבלת כוח בלוחות**: חוליית קפיץ-עומס-יתר במוט ההנעה (~280 N), ומצמד החלקה במנוע כגיבוי. ליד הקצוות ארכובה מכפילה כוח, ולכן מצמד במנוע לבד לא מספיק.
- כל מה שזז נמצא מעל 2.75 מ', והמנוע מעל 2.4 מ'. קצוות מעוגלים, פקקים בקצות המוט.
- **מפסק חירום + מתג מפתח** על הקיר בקצה הצפוני של המחיצה, בצד הפנימי, בגובה ~1.2 מ'. פין שחרור מהיר מאפשר לשחרר את הלוחות ביד.
- **כלל 0.5 מ' לא מתקיים בקצוות** בפריסה הזו: לוח 1 מגיע ל-128 מ"מ מהקיר הצפוני, ולוח 5 עובר ליד העמוד. צריך לתקן את זה בפריסה.

### חלופה B
מנוע DC + 2 מפסקי גבול + ממסר היפוך, גם בלי תכנות. אבל ההיפוך הוא עצירה-והתנעה (לא רך), מפסקים נשחקים, ומפסק תקול גורם לחריגה מהקצה. **ההמלצה: A, ארכובה-נדנדה.**

### לאישור
1. "כל קצה דלת" = הקצה העליון על הציר? או ציר בקצה האנכי, כמו ציר דלת?
2. האם 45 מ"מ עליונים בפאות ישרים?
3. האם הצירים הקיימים עומדים ב-~80 N לצד?
4. ציר 1 ב-555 מ"מ מהקיר הצפוני, והבעיה של המרווחים בקצוות.
5. להזיז 3 גלגלות מתוכננות ב-x 9.05 מזרחה, ל-x 9.32 לפחות.
6. משקל הגריד וגרירת העיפרון.
7. מותר לקדוח בתקרה למנוע?
