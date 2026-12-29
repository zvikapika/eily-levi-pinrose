# Pinrose v21: print set, all 9 types - EASIER NUT INSERTION (covers only)

**This is the set to print.** v21 = v20 with new nut slots in the 4 strap bosses of every cover. Nothing else changed:
the brackets (`pinruswall_<type>.stl`), the motor strap and the ring are the v20 files, byte for byte. Wall preparation is the same as
v20 (20 mm common channel gap, centre on the gap middle: `common/pinrose_v20_wall_prep.png`).

Pictures: `common/pinrose_v21_bosses_before_after.png` (v20 vs v21, close-up of one boss pair) and
`common/pinrose_v21_slot_section.png` (cuts through the slots with the nut).

## What changed in v21 (all 9 covers, all 4 bosses, the same everywhere)
| | v20 | v21 |
|---|---|---|
| nut slot width | 6.0 | **6.2** (nut corner to corner 6.35: it still cannot spin; it can turn at most 17.5 deg, was 10.9) |
| nut slot height | 3.1 (z 9.3 - 12.4) | **3.4** (z 9.0 - 12.4): the slot top did not move, 2.6 mm of boss above the nut as before |
| slot entry | 0.5 mm chamfer | **funnel 2 mm long**, opens to **7.9 wide x 4.5 high** at the boss face; the nut goes in at any rotation and the funnel walls turn it straight |
| in front of the slot | nothing (the nut had to be held 6.3 mm above the floor) | **flat landing**, its top exactly level with the slot floor, 7.9 wide: lay the nut on it and push it in |
| screws / nuts | M3 x 10 + M3 nut | the same |

Landing lengths: the 2 slots that face the cup: 10 mm. The 2 slots that face the tip: 9.5 mm (it stops 2 mm before the motor saddle);
the one next to the side wall is narrowed by the wall, so the nut lies fully on it up to 7.4 mm from the slot (the other 9.2 mm).

### How to put the nuts in
1. Lay the cover face down (rim up), as for printing.
2. Put the nut flat on the landing in front of the slot. Any rotation is fine.
3. Push it into the slot with a 2 or 2.5 mm hex key (or a small flat screwdriver) until it stops. It stops at the end of the slot,
   under the screw hole.
4. Fit the strap and screw the M3 x 10 in from above. The screw catches the nut while its head is still about 3 mm above the strap,
   then pulls the nut up against the slot roof (the nut sits at the same height as in v20).

## Printing
Cover: front face down, rim up, **no supports** (as before). The funnel roof is 45 deg, the slot roof is a flat bridge (6.2 - 7.0 mm,
like the 6.0 bridge in v20), the landings stand on the front face.

| part | file | qty | orientation |
|---|---|---|---|
| cover | `type_<type>/cover_<type>.stl` | 1 | front face down, rim up, no supports |
| bracket (wall part) | `type_<type>/pinruswall_<type>.stl` | 1 | wall face down, no supports (= v20 file) |
| motor strap | `common/motor_strap.stl` | 2 | as in the file (flat), no supports (= v20 file) |
| ring | `common/pinruso.stl` | 1 | as before (= v20 file) |

Hardware per unit: 4 x M3 x 10 screws + 4 x M3 hex nuts (strap to cover), 2 wall screws (bracket to wall, countersunk).

**Always pair a cover with the bracket of the SAME type.** The v21 covers fit the v20 brackets (they are the same files); only the
inside of the cover at the 4 nut slots is new. Brackets you already printed in v20 can be used.
Types: `t0` = 0, `p12` = +12, `m14` = -14, `p25` = +25, `m27` = -27, `p38` = +38, `m40` = -40, `p45` = +45, `p50` = +50 (embossed inside).

Closing and opening the cover: `common/CLOSURE.md` (v18, unchanged).
Files: `pinrose_v21_print_set.zip` = everything in this folder. `pinrose_v21_sample_m40.zip` = one complete -40 unit.
Checks: `cad/out_v21/checks.json` ALL_OK (covers changed only at the nut slots, no new clash with motor / straps / crank / bracket /
channel, nut slides from the landing to the screw axis, nut captive, hex key and screw paths, no supports) and
`cad/out_v21/checks_suite.json` ALL_OK (the full bracket / clip / snap suite of v20, run on the v21 covers).

---

<div dir="rtl">

# פינרוז גרסה 21: סט הדפסה לכל 9 הסוגים - הכנסת אומים קלה יותר (רק הכיסויים)

**זה הסט להדפסה.** גרסה 21 = גרסה 20 עם חריצי אום חדשים ב-4 הבליטות של הרצועות בכל כיסוי. שום דבר אחר לא השתנה:
התושבות לקיר (`pinruswall_<סוג>.stl`), רצועת המנוע והטבעת הן בדיוק הקבצים של גרסה 20. הכנת הקיר זהה לגרסה 20 (מרווח תעלה משותף
של 20 מ"מ, המרכז על אמצע המרווח: `common/pinrose_v20_wall_prep.png`).

תמונות: `common/pinrose_v21_bosses_before_after.png` (לפני ואחרי, תקריב של זוג בליטות) ו-`common/pinrose_v21_slot_section.png`
(חתכים דרך החריצים עם האום).

## מה השתנה בגרסה 21 (בכל 9 הכיסויים, בכל 4 הבליטות, אותו דבר בכל מקום)
- **רוחב החריץ 6.2** (היה 6.0). האום מפינה לפינה 6.35, אז הוא עדיין לא יכול להסתובב בחריץ; הוא יכול לזוז לכל היותר 17.5 מעלות.
- **גובה החריץ 3.4** (היה 3.1). תקרת החריץ לא זזה: מעל האום נשארו 2.6 מ"מ של בליטה, כמו קודם. התוספת היא כלפי מטה.
- **משפך בכניסה**, באורך 2 מ"מ, שנפתח ל-**7.9 רוחב ו-4.5 גובה** בפתח. האום נכנס בכל סיבוב, וקירות המשפך מיישרים אותו.
- **משטח הנחה שטוח** לפני כל חריץ, בדיוק בגובה רצפת החריץ, ברוחב 7.9: מניחים עליו את האום ודוחפים פנימה. באורך 10 מ"מ בשני
  החריצים שפונים לכוס, ו-9.5 מ"מ בשניים שפונים לחוד (נעצר 2 מ"מ לפני תומך המנוע). זה שליד דופן הצד מוצר קצת על ידי הדופן,
  אבל האום עדיין שוכב עליו כולו.
- ברגים ואומים: אותו דבר, M3x10 ואום M3.

### איך מכניסים את האומים
1. מניחים את הכיסוי על הפנים הקדמיות (השפה למעלה), כמו בהדפסה.
2. מניחים את האום שטוח על המשטח שלפני החריץ. לא משנה באיזה סיבוב.
3. דוחפים אותו לתוך החריץ עם מפתח אלן 2 או 2.5 מ"מ (או מברג שטוח קטן) עד שהוא נעצר. הוא נעצר בסוף החריץ, מתחת לחור הבורג.
4. מרכיבים את הרצועה ומבריגים את ה-M3x10 מלמעלה. הבורג תופס את האום כשהראש שלו עוד בערך 3 מ"מ מעל הרצועה, ואז מושך את
   האום למעלה אל תקרת החריץ (האום יושב באותו גובה כמו בגרסה 20).

## הדפסה
כיסוי: הפנים הקדמיות למטה, השפה למעלה, **בלי תמיכות** (כמו קודם). תקרת המשפך ב-45 מעלות, תקרת החריץ היא גשר שטוח (6.2 עד 7.0 מ"מ,
כמו הגשר של 6.0 בגרסה 20), ומשטחי ההנחה עומדים על הפנים הקדמיות.

ליחידה אחת מדפיסים: 1 כיסוי (`type_<סוג>/cover_<סוג>.stl`), 1 תושבת (`type_<סוג>/pinruswall_<סוג>.stl`, צד הקיר למטה, = גרסה 20),
2 רצועות מנוע (`common/motor_strap.stl`), 1 טבעת (`common/pinruso.stl`). ברגים: 4 ברגי M3x10 + 4 אומים M3, ו-2 ברגי קיר.

**תמיד להרכיב כיסוי עם תושבת מאותו סוג.** הכיסויים של גרסה 21 מתאימים לתושבות של גרסה 20 (אלה אותם קבצים); רק החלק הפנימי של
הכיסוי ליד 4 חריצי האום חדש. אפשר להשתמש בתושבות שכבר הדפסת בגרסה 20.

סגירה ופתיחה של הכיסוי: `common/CLOSURE.md` (גרסה 18, ללא שינוי).
קבצים: `pinrose_v21_print_set.zip` = כל התיקייה. `pinrose_v21_sample_m40.zip` = יחידה שלמה אחת של ‎-40.
בדיקות: `cad/out_v21/checks.json` ו-`cad/out_v21/checks_suite.json`, שתיהן ALL_OK.

</div>
