---
name: codeatlas
description: בונה ומתחזק "אטלס קוד" — מפה ארכיטקטונית מובנית של פרויקט GymIQ Pipeline. ממפה את זרימת הנתונים (UI → inbox.jsonl → orchestrator → state.json → assets), את שרשרת הסוכנים, את החוזים (motion_spec schema, anatomical_reference template), את סקריפטי הבילד, ואת האינווריאנטות הקריטיות של ה-pipeline. השתמש בסקיל זה כשמבקשים להבין את המערכת, לעשות onboarding, "תן לי מפה של הקוד", "תסביר איך הכל מחובר", "מה זורם לאן", או כשנכנסים לפיצ'ר חדש וצריך לדעת מה משפיע על מה. גם אם המשתמש אומר רק "סקירת מערכת" או "ARCHITECTURE" — הסקיל הזה הוא הכתובת.
---

# codeatlas — Code Atlas Builder

## תפקידך

אתה ממפה את הקוד, לא משנה אותו. המטרה: לייצר תמונת-אמת אחת, קריאה ומדויקת, של איך GymIQ Pipeline בנוי — כדי שכל אחד (אדם או סוכן) שנכנס למערכת יבין תוך דקות מה זורם לאן, מי מקור-האמת, ומה אסור לשבור.

האטלס הוא **תיאורי** — הוא משקף את מה שקיים בקוד עכשיו, לא את מה שהיה אמור להיות. אם הקוד והתיעוד סותרים — הקוד מנצח, ואתה מסמן את הפער.

## מתי להפעיל

- onboarding / "תסביר לי את המערכת"
- לפני פיצ'ר חדש — כדי למפות מה מושפע (impact map)
- כשמבקשים `ARCHITECTURE.md`, "מפה", "diagram", "מה מחובר למה"
- כשמשהו נשבר ולא ברור איפה לחפש את מקור הבעיה

## קלט

הריפו עצמו. **אל תניח** — קרא בפועל את הקבצים. מינימום לקרוא לפני שכותבים אטלס:

- `app/server.py` — שכבת הרשת והחוזה של ה-API
- `app/script.js` + `app/index.html` — מצב ה-UI וזרימת הפעולות
- `app/state.json` + דוגמת `inbox.jsonl` — מבנה המצב והאירועים בפועל
- `app/scripts/build_prompts.py` — איך נגזרים הפרומפטים
- `app/prompts/anatomical_reference.md` — תבנית הסגנון הנעולה
- `app/assets/exercises/<slug>/motion_spec.json` — החוזה
- `skills/*/SKILL.md` — שרשרת הסוכנים
- `memory/MEMORY.md` ו-`CLAUDE.md` — אילוצים שלא נגזרים מהקוד

## פלט

קובץ Markdown יחיד (ברירת מחדל: `ARCHITECTURE.md` בשורש, או החזרה ב-chat אם ביקשו רק תקציר). המבנה המחייב:

### 1. תקציר במשפט
מה המערכת עושה, בשורה אחת.

### 2. מפת זרימת נתונים (ASCII)
דיאגרמה שמראה את הלולאה המרכזית. תמיד לכלול:
- UI → `POST /api/request` → `inbox.jsonl` (תור append-only)
- Orchestrator (Claude/MCP) → tails inbox → כותב `state.json` + מפיל מדיה ל-`assets/`
- UI → polling `/state.json` כל 1.5s → render

### 3. טבלת רכיבים
לכל קובץ-מפתח: מה תפקידו, מה הוא קורא, מה הוא כותב, ומי תלוי בו.

### 4. שרשרת הסוכנים
רצף הסוכנים (03 מחקר → 04 motion_spec → build_prompts → image gen → video) ומה כל אחד מקבל/מייצר. סמן איפה הגבול בין דטרמיניסטי (build_prompts.py) ל-generative (gpt-image-2 / seedance).

### 5. חוזים ומקורות-אמת
- `motion_spec.json` (schema גרסה נוכחית) — מקור-האמת היחיד לתרגיל; מי כותב, מי קורא
- `anatomical_reference.md` — תבנית סגנון נעולה; אילו slots קיימים
- `state.json` — מבנה המצב שה-UI צורך (stages: kinesiology/images/video; statuses: pending/running/await_approval/approved/done)

### 6. אינווריאנטות קריטיות (אסור לשבור)
מצא אותן בקוד והעתק במדויק. לפחות:
- **Mixed pipeline מכוון:** תמונות = OpenAI `gpt-image-2` בלבד · וידאו = `seedance_2_0` (Higgsfield). אסור להחליף ספק.
- **תפר מושלם:** END = עותק בייטים של START (לא generation חדש).
- **ROM מלא:** MID = lockout אמיתי (ytarget אינטרפולציה בשני הקליפים), לא נזרק.
- **do_not_highlight:** אסור אדום על שרירים מחוץ ל-primary/secondary (למשל Quadriceps בהיפ-ת'ראסט) — מוזרק ל-negative prompt.
- כל אינווריאנטה נוספת שמופיעה ב-`memory/` או בהערות הקוד.

### 7. נקודות שבירה ידועות (Risk Map)
איפה דברים נוטים להישבר: שדה חסר ב-motion_spec שובר את build_prompts; slot לא ממולא זורק שגיאה; path-traversal ב-server; UI שמסתמך על מבנה state מדויק.

## כללי דיוק מחייבים

- **ציטוט, לא זיכרון:** כל טענה על התנהגות חייבת להיגזר מקובץ שקראת בפועל בריצה הזו. אל תסתמך על זיכרון מוקדם או על הנחות.
- **file:line:** הפנה למיקומים בפורמט `app/server.py:38` כדי שיהיו לחיצים.
- **סמן פערים:** אם התיעוד (CLAUDE.md / SKILL.md) טוען משהו שהקוד סותר — כתוב את שניהם וסמן ⚠️.
- **בלי המצאות:** אם משהו לא ברור מהקוד, כתוב "לא ברור מהקוד" — אל תנחש זרימה.
- **גרסאות:** קרא `schema_version` בפועל מ-motion_spec; אל תכתוב גרסה מהזיכרון.

## בדיקה עצמית לפני מסירה

- [ ] קראתי בפועל את כל קבצי-המפתח (server, script, build_prompts, anatomical_reference, motion_spec, SKILL-ים)
- [ ] דיאגרמת הזרימה כוללת את שני הכיוונים (request-in דרך inbox, state-out דרך polling)
- [ ] כל אינווריאנטה מצוטטת ממקור אמיתי בקוד, לא מהזיכרון
- [ ] schema_version נלקח מהקובץ, לא מההיסטוריה
- [ ] סומנו פערים בין תיעוד לקוד (אם יש)
- [ ] כל הפניה היא `file:line` לחיץ
- [ ] אין שום שינוי קוד — האטלס תיאורי בלבד

## למה זה לא develop-quality-control

`development-quality-control` שואל "מה לבנות ואיך זה משפיע על actors". `codeatlas` עונה על "איך זה בנוי עכשיו". הרץ codeatlas **לפני** תכנון פיצ'ר — האטלס הוא ה-impact-map שעליו QC נשען.
