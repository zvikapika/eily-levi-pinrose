# קבצים להדפסה (הגרסאות האחרונות)
- `1_unit_v12`: היחידה, גרסה 12 - 7 סטים מלאים, סט לכל זווית (0, ‎+12, ‎-14, ‎+25, ‎-27, ‎+38, ‎-40 מעלות). בתיקייה `type_<סוג>`
  יש כיסוי (`cover_<סוג>.stl`) ותושבת קיר משלו (`pinruswall_<סוג>.stl`). בכיסוי יש חריצים מודפסים מדויקים, והתעלה האמיתית
  עוברת ישר דרך היחידה בלי שום חיתוך. בתיקייה `common`: רצועת המנוע והטבעת, משותפות לכל הסוגים. כל קובץ STL נמצא כאן בנפרד,
  וגם כולם יחד ב-`pinrose_v12_printables.zip`. על כל כיסוי ועל כל תושבת מוטבע הסוג מבפנים (למשל ‎"+25").
  כמויות לפי Version 2 (כיסוי + תושבת מכל סוג): ‏0: 8, ‏+12: 12, ‏-14: 5, ‏+25: 4, ‏-27: 4, ‏+38: 6, ‏-40: 11 (סה"כ 50).
  בנוסף: 100 רצועות מנוע (2 ליחידה) ו-50 טבעות.
- `1_unit_v11`, `1_unit_v10`, `1_unit_v9`: גרסאות קודמות (קטעי תעלה / חריצים עם קצוות מוסתרים / רצועת חיתוך) - לא להדפיס מהן סדרה
- `2_cutting_jigs`: תבניות החיתוך לחריץ בדופן (צד ישר / קצה מעוגל)
- `3_connectors`: מחברים לתעלות 17×17

The originals are generated in cad/out_v12, cad/out_jig and cad/out_connectors; this folder holds copies of the latest
versions to print (each STL separately, plus the same files in one zip).

v12 print notes (Ultimaker 2+, 0.4 nozzle):
- `type_<type>/cover_<type>.stl`: front face down, rim up, as before. The notches open upward: **no supports, no bridges** (every type).
- `type_<type>/pinruswall_<type>.stl`: wall face down, **no supports**. The tunnel over the channel has an 18 mm roof that the printer
  bridges between the tunnel's two walls (normal bridging; Cura does it by default).
- `common/motor_strap_v12.stl` (2 per unit), `common/pinruso.stl`: as before.
- Keep each cover with the bracket of the SAME type (the type text is embossed inside both). A bracket only fits its own channel line.
- Install: fix the straight channel on the wall (not cut at the unit), screw the bracket over it (its tunnel straddles the channel; the
  second screw position differs per type), pass the motor leads through the roof window into the channel (open the lid there; it is
  hidden inside the unit), then press the cover on.

v9 band cuts (old): tilt 0: -10.5 to +10.5; tilt 20: 0 to +21 on the near-square side, -21 to +7 on the steep side.
