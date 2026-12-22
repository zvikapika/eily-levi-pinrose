# Pinrose v19: print set, all 9 types (v17 cover with new strap bosses + v18 bracket)

**This is the set to print.** Each type has its own cover and its own bracket. The motor strap and the ring are the same for every type.

## What changed in v19 (cover only, and only at the 4 strap bosses)
The top of the strap bosses tore off when the screws were taken out. The fix:
- **Square bosses, 12 x 12 mm** (they were round, Ø10), with a 2 mm 45° flare where they meet the front face. The two bosses
  of the 2nd strap are joined to the side wall. On each side of the nut there is now 3.0 mm of wall toward the outside and at least
  2.0 mm toward the motor (on the round boss it was 2.0 mm in the middle, thinning to almost nothing at the edges). The material
  that holds the boss top above the nut is about 77 mm² in cross-section (it was 33-36 mm²), a bit more than twice as much.
- **Wider nut slot**: 6.0 mm wide (was 5.9) and 3.1 mm high (was 2.8), with a 0.5 mm 45° chamfer on all four edges of the entry,
  so the nut goes in more easily. It still stops at the screw hole and can't spin: it can turn only about 11°.
- **The nut sits exactly where it did before**, with the same 2.6 mm of boss above it. The boss isn't taller and the nut isn't deeper.
  The extra 0.3 mm of slot height is below the nut.
- Screw: **M3 x 10, as before.** Ear 3 + gap 0.5 + 2.6 above the nut + nut 2.4 = 8.5 mm, so the tip comes out 1.5 mm past the nut
  and stays 1.5 mm above the bottom of the hole.
- Everything else on the cover (shell, cup, clip windows, arc grooves, channel notches, labels) is the v17 cover, unchanged.
- The bracket is the v18 bracket (the same files). It was checked again on the new covers with the full v18 check suite.

## Per unit, print
| part | file | qty | orientation |
|---|---|---|---|
| cover | `type_<type>/cover_<type>.stl` | 1 | front face down, rim up, **no supports** (the nut-slot roof is a 6.0 mm bridge; the entry chamfers are 45°) |
| bracket (wall part) | `type_<type>/pinruswall_<type>.stl` | 1 | wall face down, no supports |
| motor strap | `common/motor_strap.stl` | 2 | as in the file (flat), no supports |
| ring | `common/pinruso.stl` | 1 | as before |

Hardware per unit: **4 x M3 x 10 screws + 4 x M3 hex nuts** (strap to cover), **2 wall screws** (bracket to wall, 4 mm wood/plug screws, countersunk).

Types (the type is embossed inside each cover and bracket; always pair a cover with the bracket of the SAME type):
`t0` = 0, `p12` = +12, `m14` = -14, `p25` = +25, `m27` = -27, `p38` = +38, `m40` = -40, `p45` = +45, `p50` = +50.
Quantities from Version 2: 0: 8, +12: 12, -14: 5, +25: 4, -27: 4, +38: 6, -40: 11 (+45 / +50: not given yet).

Nuts: push the nut into the side slot flat (one flat facing each slot wall) until it stops at the hole. Do this before the motor goes in.
The strap-1 slots open toward the cup and the strap-2 slots open toward the tip.

Closing and opening the cover: `common/CLOSURE.md` (v18, unchanged).

Files: `pinrose_v19_print_set.zip` = everything in this folder. `pinrose_v19_sample_m40.zip` = one complete -40 unit
(cover, bracket, strap, ring, this README).
Checks: `cad/out_v19/checks.json` ALL_OK and `cad/out_v19/v18_bracket_recheck/checks.json` ALL_OK.

---

# פינרוז גרסה 19: סט הדפסה לכל 9 הסוגים (כיסוי v17 עם בליטות חדשות לרצועות + תושבת v18)

**זה הסט להדפסה.** לכל סוג יש כיסוי ותושבת משלו. רצועת המנוע והטבעת זהות לכל הסוגים.

## מה השתנה בגרסה 19 (רק בכיסוי, ורק ב-4 הבליטות של הרצועות)
- **בליטות מרובעות 12x12 מ"מ** (במקום עגולות Ø10), עם מעבר משופע של 2 מ"מ ב-45° אל הפנים הקדמיות. שתי הבליטות של הרצועה
  השנייה מחוברות לדופן. מכל צד של האום יש עכשיו 3.0 מ"מ דופן כלפי חוץ ולפחות 2.0 מ"מ לכיוון המנוע. החומר שמחזיק את החלק
  העליון מעל האום גדול בקצת יותר מפי 2 (בערך 77 ממ"ר בחתך, במקום 33-36).
- **חריץ אום רחב יותר**: רוחב 6.0 (היה 5.9), גובה 3.1 (היה 2.8), עם שיפוע של 0.5 מ"מ ב-45° בכניסה, כדי שהאום ייכנס בקלות.
  האום עדיין נעצר בחור של הבורג ולא מסתובב.
- **האום יושב בדיוק באותו מקום כמו קודם**, עם אותם 2.6 מ"מ של בליטה מעליו. הבליטה לא גבוהה יותר והאום לא עמוק יותר.
- בורג: **M3x10 כמו קודם**. הקצה עובר את האום ב-1.5 מ"מ.
- כל השאר בכיסוי זהה לגרסה 17. התושבת היא של גרסה 18 (אותם קבצים), ונבדקה שוב על הכיסויים החדשים.

## ליחידה אחת מדפיסים
1 כיסוי (`type_<סוג>/cover_<סוג>.stl`, פנים קדמיות למטה, בלי תמיכות), 1 תושבת (`type_<סוג>/pinruswall_<סוג>.stl`, צד הקיר למטה),
2 רצועות מנוע (`common/motor_strap.stl`), 1 טבעת (`common/pinruso.stl`).
ברגים: 4 ברגי M3x10 + 4 אומים M3, ו-2 ברגי קיר.
