# קבצים להדפסה (הגרסאות האחרונות)
- `1_unit_v11`: היחידה, גרסה 11 - 7 סוגי כיסויים (0, ‎+12, ‎-14, ‎+25, ‎-27, ‎+38, ‎-40 מעלות) שלכל אחד מהם שני קטעי תעלה מודפסים
  (17×17, שלוש דפנות, פתוחים לכיוון הקיר, 20 מ"מ גלויים על ציר התעלה) עם צוואר שנכנס לתוך התעלה האמיתית; תושבת קיר אחת לכל הסוגים,
  רצועת מנוע, טבעת. כל קובץ STL נמצא כאן בנפרד, וגם כולם יחד ב-`pinrose_v11_printables.zip`.
  כמויות לפי Version 2: ‏0: 8, ‏+12: 12, ‏-14: 5, ‏+25: 4, ‏-27: 4, ‏+38: 6, ‏-40: 11. בכל יחידה: כיסוי אחד מהסוג שלה, תושבת אחת, 2 רצועות מנוע, טבעת אחת.
- `1_unit_v10`, `1_unit_v9`: גרסאות קודמות (חריצים / רצועת חיתוך) - לא להדפיס מהן סדרה
- `2_cutting_jigs`: תבניות החיתוך לחריץ בדופן (צד ישר / קצה מעוגל)
- `3_connectors`: מחברים לתעלות 17×17

The originals are generated in cad/out_v11, cad/out_jig and cad/out_connectors; this folder holds copies of the latest
versions to print (each STL separately, plus the same files in one zip).

v11 print notes (Ultimaker 2+, 0.4 nozzle):
- `cover_<type>.stl`: front face down, rim up, as before. **Supports are needed under the two stubs (every type)**: their front
  faces hang 33 mm above the plate. In Cura: support on, placement "Touching build plate", tree support, support interface on,
  support Z distance 0.2. Nothing inside the unit needs support, and the inside of each stub needs none (it opens upward).
  The stub front face is seen from the room: check it after removing the support and sand lightly if needed.
- `pinruswall_v11.stl` (the same for all types): wall face down, no supports. `motor_strap_v11.stl`, `pinruso.stl`: as before.
- Before a batch: print ONE cover and check the neck in a piece of the real channel. The neck assumes a 15 × 15 inner size
  (1.0 mm walls); measure the real channel with a caliper first.

v9 band cuts (old): tilt 0: -10.5 to +10.5; tilt 20: 0 to +21 on the near-square side, -21 to +7 on the steep side.
