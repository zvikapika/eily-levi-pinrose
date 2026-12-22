# Pinrose v20: print set, all 9 types, ONE common channel gap (20 mm, every type centred)

**This is the set to print.** Each type has its own cover and its own bracket. The motor strap and the ring are the same for every type.

## Wall preparation (the same for every wall and every type)
**Cut every channel line straight with a 20 mm gap between the two channel ends. The Pinrose centre goes on the gap middle.**
1. On each channel line, cut the two 17 x 17 channels square (straight cut), so their ends are exactly **20 mm** apart. Mark the middle
   of the gap. All walls can be prepared this way before the types are chosen.
2. Later, put any type over the gap, turned to its angle, with its centre on the mark. From the outside it looks as before: the channel
   goes in on one side and comes out on the other. The extra channel length goes deeper inside the Pinrose and is hidden.
3. In every type each channel end goes at least 10 mm inside on its centre line and at least 7.9 mm at every corner (rule: >= 5.5).
   +12 sits 0.1 mm off the mark (the rule allows no closer); this is well inside the cutting tolerance.

Diagram: `common/pinrose_v20_wall_prep.png`.

## What changed in v20 (vs v19)
- **All 9 brackets (`pinruswall_<type>.stl`)**: the slots for the channel (reliefs) are longer, because the channel goes deeper on one
  or both sides (0 to 14.9 mm deeper, see the table). Wall screw 2 moves along the centre line where a longer slot came near it:
  -27 y 93.25, +38 y 92.75, -40 y 91.5, +45 y 91.75, +50 y 91.5 (the others stay at y 95). Wall screw 1 is unchanged (y 15.5).
- **Covers +38, -40, +45, +50**: ONE side-clip window (the one on the steep side) moved along its straight side, and the clip finger in
  the bracket moved with it: +38 right 2.3 mm, -40 left 2.9 mm, +45 right 5.5 mm, +50 right 9.1 mm (toward the tip). Nothing else
  on these covers changed (same window size; square strap bosses, nut slots, grooves, notches and labels exactly as v19).
- **Covers 0, +12, -14, +25, -27**: unchanged, **byte-identical copies of the v19 files**.
- Motor strap and ring: the v19 files (one strap and one ring for all types).
- Clip numbers, arc snaps, plate clearance 0.10, nut slot, M3 x 10: all as v18 / v19.

| type | gap | centre off the mark | left: in / corner min / deeper than v19 | right: in / corner min / deeper than v19 | channel to motor/straps/crank | slot to clip | wall screw 2 | cover |
|---|---|---|---|---|---|---|---|---|
| 0 | 20.0 | 0 | 10.6 / 8.2 / +0.6 | 10.9 / 8.5 / +0.9 | 6.9 | 4.7 | 95 | = v19 |
| +12 | 20.0 | 0.1 | 10.0 / 9.4 / 0 | 12.6 / 8.1 / +2.6 | 6.2 | 4.0 | 95 | = v19 |
| -14 | 20.0 | 0 | 12.9 / 8.0 / +2.5 | 10.1 / 9.8 / +0.1 | 6.4 | 3.9 | 95 | = v19 |
| +25 | 20.0 | 0 | 10.1 / 8.7 / +0.1 | 16.7 / 9.2 / +3.7 | 5.3 | 2.7 | 95 | = v19 |
| -27 | 20.0 | 0 | 17.1 / 9.2 / +3.7 | 10.5 / 8.8 / +0.5 | 5.6 | 2.5 | 93.25 | = v19 |
| +38 | 20.0 | 0 | 11.4 / 7.9 / +1.4 | 24.3 / 12.5 / +7.0 | 4.9 | 2.0 | 92.75 | right window moved 2.3 |
| -40 | 20.0 | 0 | 25.5 / 12.9 / +7.4 | 12.0 / 8.2 / +2.0 | 5.1 | 2.0 | 91.5 | left window moved 2.9 |
| +45 | 20.0 | 0 | 12.6 / 7.9 / +2.4 | 31.6 / 16.2 / +10.7 | 4.7 | 2.0 | 91.75 | right window moved 5.5 |
| +50 | 20.0 | 0 | 13.9 / 8.2 / +2.7 | 39.6 / 20.4 / +14.9 | 4.6 | 2.0 | 91.5 | right window moved 9.1 |

All lengths in mm. "Left/right" as seen from the room. "in" = how far the channel end goes inside the inner wall on its centre line.

## Per unit, print
| part | file | qty | orientation |
|---|---|---|---|
| cover | `type_<type>/cover_<type>.stl` | 1 | front face down, rim up, no supports |
| bracket (wall part) | `type_<type>/pinruswall_<type>.stl` | 1 | wall face down, no supports |
| motor strap | `common/motor_strap.stl` | 2 | as in the file (flat), no supports |
| ring | `common/pinruso.stl` | 1 | as before |

Hardware per unit: 4 x M3 x 10 screws + 4 x M3 hex nuts (strap to cover), 2 wall screws (bracket to wall, countersunk).

**Always pair a cover with the v20 bracket of the SAME type.** The +38 / -40 / +45 / +50 v20 covers do not fit older brackets and the
older covers of these 4 types do not fit the v20 brackets (the clip moved). The 5 other covers (0, +12, -14, +25, -27) are the v19
covers: covers already printed in v19 for those types fit the v20 brackets.
Types: `t0` = 0, `p12` = +12, `m14` = -14, `p25` = +25, `m27` = -27, `p38` = +38, `m40` = -40, `p45` = +45, `p50` = +50 (embossed inside).

Closing and opening the cover: `common/CLOSURE.md` (v18, unchanged).
Files: `pinrose_v20_print_set.zip` = everything in this folder. `pinrose_v20_sample_m40.zip` = one complete -40 unit.
Checks: `cad/out_v20/checks.json` ALL_OK (gap rule, covers, clearances) and `cad/out_v20/checks_suite.json` ALL_OK (full v18 bracket suite).

---

# פינרוז גרסה 20: סט הדפסה לכל 9 הסוגים, מרווח תעלה אחד משותף (20 מ"מ, כל הסוגים ממורכזים)

**זה הסט להדפסה.** לכל סוג יש כיסוי ותושבת משלו. רצועת המנוע והטבעת זהות לכל הסוגים.

## הכנת הקיר (אותו דבר לכל קיר ולכל סוג)
**חותכים כל קו תעלה עם מרווח של 20 מ"מ בין שני הקצוות. מרכז הפינרוז יושב על אמצע המרווח.**
1. בכל קו תעלה חותכים את שתי התעלות (17x17) חיתוך ישר, כך שהקצוות יהיו בדיוק **20 מ"מ** זה מזה, ומסמנים את אמצע המרווח.
   אפשר להכין ככה את כל הקירות לפני שבוחרים סוגים.
2. אחר כך שמים כל סוג מעל המרווח, מסובב לזווית שלו, כשהמרכז שלו על הסימון. מבחוץ זה נראה כמו קודם. האורך הנוסף של התעלה
   נכנס עמוק יותר לתוך הפינרוז ומוסתר.
3. בכל הסוגים כל קצה תעלה נכנס לפחות 10 מ"מ במרכז ולפחות 7.9 מ"מ בכל פינה (הכלל: 5.5 לפחות). ‎+12 יושב 0.1 מ"מ מהסימון -
   הרבה פחות מסבולת החיתוך.

שרטוט: `common/pinrose_v20_wall_prep.png`.

## מה השתנה בגרסה 20 (לעומת 19)
- **כל 9 התושבות**: החריצים לתעלה ארוכים יותר (התעלה נכנסת עמוק יותר, 0 עד 14.9 מ"מ). בורג קיר 2 זז לאורך הציר איפה שהחריץ
  התקרב אליו: ‎-27 ל-93.25, ‎+38 ל-92.75, ‎-40 ל-91.5, ‎+45 ל-91.75, ‎+50 ל-91.5 (בשאר נשאר 95). בורג קיר 1 לא זז.
- **כיסויים ‎+38, ‎-40, ‎+45, ‎+50**: חלון קליפס אחד (בצד התלול) זז לאורך הדופן הישרה, והקליפס בתושבת זז איתו: ‎+38 ימין 2.3 מ"מ,
  ‎-40 שמאל 2.9, ‎+45 ימין 5.5, ‎+50 ימין 9.1 (לכיוון החוד). שום דבר אחר בכיסויים האלה לא השתנה.
- **כיסויים 0, ‎+12, ‎-14, ‎+25, ‎-27**: ללא שינוי, **עותק זהה בדיוק של קבצי גרסה 19**.
- רצועת המנוע והטבעת: קבצי גרסה 19 (אחת לכל הסוגים).

## ליחידה אחת מדפיסים
1 כיסוי (`type_<סוג>/cover_<סוג>.stl`, פנים קדמיות למטה, בלי תמיכות), 1 תושבת (`type_<סוג>/pinruswall_<סוג>.stl`, צד הקיר למטה),
2 רצועות מנוע (`common/motor_strap.stl`), 1 טבעת (`common/pinruso.stl`). ברגים: 4 ברגי M3x10 + 4 אומים M3, ו-2 ברגי קיר.

**תמיד להרכיב כיסוי עם תושבת v20 מאותו סוג.** הכיסויים החדשים של ‎+38 / ‎-40 / ‎+45 / ‎+50 לא מתאימים לתושבות ישנות, והכיסויים
הישנים של 4 הסוגים האלה לא מתאימים לתושבות v20. כיסויים של 0, ‎+12, ‎-14, ‎+25, ‎-27 שכבר הודפסו בגרסה 19 מתאימים לתושבות v20.
