# קבצים להדפסה (הגרסאות האחרונות)
- `1_unit_v9`: היחידה, גרסה 9 (כיסוי עם רצועה דקה ברוחב 42 מ"מ בכל דופן ישרה, כך שהתעלה עוברת דרך היחידה בהטיה 0 / ‎+20 / ‎-20 מעלות; תושבת קיר, רצועות מנוע, טבעת). כל קובץ STL נמצא כאן בנפרד, וגם כולם יחד ב-`pinrose_v9_printables.zip`
- `2_cutting_jigs`: תבניות החיתוך לחריץ בדופן (צד ישר / קצה מעוגל) - עדיין שימושיות לפתח במקום אחר
- `3_connectors`: מחברים לתעלות 17×17

The originals are generated in cad/out_v9, cad/out_jig and cad/out_connectors; this folder holds copies of the latest
versions to print (each STL separately, plus the same files in one zip). v8 stays in cad/out_v8. Print `pinrus_v9.stl`
front face down as before, no supports. Ultimaker 2+ with the 0.4 nozzle: keep the wall line width at 0.4 so the 0.8 mm band
prints as exactly 2 lines.

Cuts in the band (marks below the band, measured from the centre mark, + = toward the tip):
- tilt 0: both sides from -10.5 to +10.5 (21 mm)
- tilt 20 (either direction): on the side the channel meets nearly square, from the centre mark to the tip-side band edge
  (0 to +21); on the side it meets at a steep angle, from the round-end band edge to the +7 mark (-21 to +7, 28 mm).
