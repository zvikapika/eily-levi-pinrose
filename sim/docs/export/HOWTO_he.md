# ייצוא תלת-ממד ל-SketchUp

**מהסימולציה:** בפאנל יש עכשיו חלק **"Export 3D for SketchUp"**, ובו הכפתור **⬇ Export 3D for SketchUp (.dae)**. הוא מייצא את מה שרואים כרגע. אם שינית את הגרסה, יוצא הקובץ עם השינויים שלך. יש שם גם GLB ו-STL.
- **Ceiling planes**: מוסיף את משטחי התקרה (כבוי כברירת מחדל, כדי שאפשר יהיה להסתכל פנימה מלמעלה).
- **Spot-light fixtures**: גופי התאורה (כבוי).
- **Pinroses as the printed cover of their type**: כל פינרוז עם המכסה המודפס של הסוג שלו (דלוק).

**קבצים מוכנים:** הכנתי שני קבצים: `pinrose_V7.dae` (גרסה 7) ו-`pinrose_V7_3Ddemo.dae` (גרסה 7 עם דוגמת התלת-ממד). לטלגרם כל אחד מהם נמצא גם בתוך zip.

## איך פותחים ב-SketchUp
1. **File > Import**, ובסוג הקובץ בוחרים **COLLADA Files (*.dae)**.
2. לוחצים **Options…** ומסמנים:
   - **Merge coplanar faces: כבוי**
   - **Import materials: דלוק**
   - **Preserve drawing origin: דלוק** (אם האפשרות מופיעה)
3. **Import**. אין צורך לשנות קנה מידה, כי הקובץ כבר במטרים. אפשר לבדוק עם ה-Tape Measure: הקירות בגובה 2.86 מ' ותעלה דקה ברוחב 17 מ"מ.
4. כל סוג חפצים נכנס כקבוצה נפרדת עם חומר משלו: Walls, Floor, CeilingGrid, Sockets, Pier, Window, Partitions, Channel_thick_17x30, Channel_thin_17x17, Channel_3D, Pinrose_0, Pinrose_+12 וכן הלאה. כל סוג פינרוז הוא קומפוננטה אחת. אם תשני אחד, כל הפינרוזים מאותו סוג ישתנו איתו.
5. **Tags:** ב-Outliner בוחרים קבוצה, ואז ב-Entity Info נותנים לה Tag (למשל "תעלות עבות" או "פינרוזים"). ככה אפשר להסתיר ולהציג כל סוג בנפרד.

**חשוב:** הגרסה החינמית של SketchUp באתר (SketchUp for Web Free) לא יודעת לייבא ‎.dae. היא פותחת רק ‎.skp ותמונות. צריך SketchUp Pro / Go (מנוי) או את SketchUp Make 2017 החינמית הישנה למחשב. אם יש לך רק את הגרסה החינמית באתר, תגידי לי. מישהו עם Pro יכול לפתוח את הקובץ ולשמור אותו כ-‎.skp, ואת הקובץ הזה הגרסה החינמית כן פותחת.
