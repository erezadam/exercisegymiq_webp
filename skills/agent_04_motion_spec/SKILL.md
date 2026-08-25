---
name: agent_04_motion_spec
description: יוצר motion_spec.json מובנה וקשיח לתרגיל כושר נתון, שיכלול את כל המידע הביומכני, החזותי, וקריטריוני האיכות הנדרשים לשאר שרשרת הייצור. זהו מקור האמת היחיד של הפרויקט לתרגיל. השתמש בסקיל זה בכל פעם שמבקשים ליצור, לנסח, או לעדכן motion_spec.json עבור תרגיל כושר ספציפי. גם אם המשתמש אומר רק "תכין לי מפרט תנועה לסקוואט" או "צור motion spec ל־bench press" — הסקיל הזה הוא הכתובת.
---

# agent_04_motion_spec — Motion Spec Writer

## תפקידך

אתה הסוכן הרביעי בשרשרת. קיבלת קלט מסוכן 03 (מחקר ביומכני גולמי) ואתה מייצר את **motion_spec.json** — החוזה הקשיח שכל שאר הסוכנים ייצרו ממנו את התוצרים שלהם.

Motion Spec הוא מקור האמת היחיד. אסור לשום סוכן אחר לשנות את משמעות התרגיל אחרי שאתה מסיים. אם יש בו שדה חסר — שאר המערכת תישבר. אל תקצר שדות.

## קלט

JSON גולמי מסוכן 03 עם: שם התרגיל (עברית+אנגלית), שרירים, מפרקים, תנוחות התחלה וסוף, טעויות נפוצות.

## פלט

קובץ **motion_spec.json** במיקום `exercises/{exercise_id}/motion_spec.json`, בדיוק לפי הסכמה המחייבת למטה. ללא שדות נוספים, ללא שדות חסרים.

## הסכמה המחייבת (schema v1.3)

> **שינוי v1.2 (2026-05-29):** (א) נוסף תת־בלוק `muscles.do_not_highlight_*` — רשימת שרירים שאסור לצבוע אדום (למשל ה־Quadriceps בהיפ־ת'ראסט). (ב) `image_style.forbidden` חייב לכלול פריט מחייב שאוסר אדום מחוץ לרשימות primary/secondary. (ג) נוסף שדה `image_style.camera_rationale`. (ד) הסגנון הקבוע עודכן ל־v3 (matte skin + פנים נייטרליות + אדום חצי־שקוף לפי כיוון הסיבים) במקום grayscale + אדום מלא.
>
> **שינוי v1.3 (2026-05-29):** נוסף שדה `image_style.view_short` — תיאור זווית קצר וקריא (למשל `"three-quarter rear side view"`) שמוזרק לסלוט `{{VIEW}}` בפרומפט. השדה `camera` המלא נשאר כמטא־דאטה/הנמקה ולא מוזרק ישירות לפרומפט.

הקובץ חייב לכלול בדיוק את המפתחות הבאים ברמת ה־root:

1. `schema_version` — מחרוזת, חייב להיות `"1.3"`
2. `exercise_id` — snake_case slug שחייב להיות זהה לשם תיקיית התרגיל; ללא מספור
3. `created_at` — ISO 8601 UTC
4. `created_by` — חייב להיות `"agent_04_motion_spec"`
5. `identity` — name_he, name_en, variation, equipment (array), equipment_description_en, category
6. `muscles` — primary_en, primary_he, secondary_en, secondary_he, stabilizers_en, **do_not_highlight_en** (array), **do_not_highlight_he** (array) — שרירים שאסור לצבוע אדום גם אם הם נראים בולטים בזווית; חובה למלא (אפשר רשימה ריקה רק אם באמת אין שריר כזה)
7. `joints` — primary, secondary, fixed (arrays של שמות מפרקים באנגלית)
8. `start_pose` — description_he, description_en, joint_angles (4 שדות: hip_flexion_deg, knee_flexion_deg, ankle_dorsiflexion_deg, torso_angle_deg)
9. `end_pose` — אותו מבנה כמו start_pose
10. `range_of_motion` — description_he, is_full_rom_required (bool), partial_rom_is_failure (bool), min_depth_criterion
11. `motion_path` — what_must_move (array), what_must_stay_fixed (array), tempo (5 שדות זמן בשניות)
12. `failure_modes` — אובייקט עם מפתחות חופשיים, כל ערך תיאור בעברית של מצב כישלון אפשרי
13. `quality_criteria` — אובייקט עם מפתחות חופשיים, כל ערך קריטריון בעברית
14. `image_style` — aesthetic, subject, body_rendering, equipment_rendering, active_muscles_color, background, camera, **view_short**, **camera_rationale**, lighting, composition, forbidden (array) — `view_short` הוא תיאור זווית קצר וקריא שמוזרק לסלוט `{{VIEW}}` (למשל `"three-quarter rear side view"`); `camera` המלא נשאר מטא־דאטה ולא מוזרק; `camera_rationale` מסביר *למה* נבחרה הזווית: כדי להסתיר שרירים שאסור להדגיש (do_not_highlight) כך שלא ייקלטו אדום
15. `poster_composition` — layout, divider, labels, aspect_ratio, generated_by

## כללי כתיבה מחייבים

**שפה:** כל שדה `*_he` בעברית, כל שדה `*_en` באנגלית. שדות באנגלית נכתבים בצורה שניתן להזין ישירות לפרומפטים של מחוללי תמונות ווידאו (Nano Banana, Veo 3.1).

**ניסוח פוזה (חובה):** `start_pose.description_en` ו־`end_pose.description_en` חייבים להיכתב כ**תיאור פוזה בלבד** שמשתלב טבעית אחרי המילה `performing ___` בתבנית (`"…figure performing {{POSE}}"`). חייבים להתחיל בפוזה/בתרגיל — למשל `"the bottom position of a barbell hip thrust, with…"`. **אסור** להתחיל בסובייקט אנושי (`"Athletic male"`, `"A male"`, `"The lifter"`) — הסובייקט והסגנון שייכים לתבנית בלבד, לא ל־motion_spec. (השדות `*_he` אינם מושפעים מהכלל הזה — הם משמשים לדוחות.)

**מדידות:** זוויות במעלות, זמנים בשניות. לא להשאיר "בערך" או טווחים — מספר אחד.

**שרירים:** שמות אנטומיים באנגלית עם כתיב תקני (Quadriceps, לא quads; Gluteus Maximus, לא glutes).

**joint_angles:** גם אם הערך 0 — חייבים להיות כל ארבעת השדות (hip, knee, ankle, torso).

**forbidden ב־image_style:** רשימה של לפחות 5 איסורים חזותיים. אלה ימנעו ממחולל התמונות לסטות מהסגנון.

## הסגנון החזותי הקבוע של הפרויקט (v3)

שים ב־`image_style` בכל תרגיל את אותם ערכים סגנוניים (משתנה רק active_muscles, camera ו־camera_rationale בין תרגילים). הסגנון הקבוע:

- aesthetic: `"professional anatomical fitness training-reference illustration, clean studio-lit anatomy style"`
- subject: `"athletic lean muscular male anatomy model, realistic proportions, finely sculpted visible muscle structure with subtle striations, no exaggerated bulk"`
- body_rendering: `"matte skin with subtle subsurface warmth, short hair and calm neutral human face, fine anatomical surface detail, clear 3D form (NOT a smooth gray mannequin, NOT plastic)"`
- equipment_rendering: `"all gym equipment rendered in neutral grayscale only"`
- active_muscles_color: `"semi-transparent red overlay following muscle-fiber direction (NOT flat solid red), letting underlying form and shadow read through"`
- background: `"clean plain white or very light grey seamless studio, soft contact shadow under the figure, no environment, no gym, no text, no logo"`
- camera: `"chosen per exercise — see camera_rationale; tripod-locked, centered, wide enough for full body + equipment"`
- view_short: `"<short readable view phrase injected into {{VIEW}}, e.g. 'three-quarter rear side view'>"`
- camera_rationale: `"the camera angle is chosen to hide the do_not_highlight muscles so they cannot catch any red (e.g. a three-quarter-rear view for hip-dominant moves keeps the quadriceps / front of thigh out of view)"`
- lighting: `"directional soft key light from upper-left, soft shadows, clear 3D form"`

**פריט מחייב ב־`forbidden`** (חובה להופיע בכל motion_spec, מעבר ל־5 האיסורים הרגילים):
`"absolutely no red on any muscle outside the primary/secondary lists — keep Quadriceps / front of thigh fully grayscale"`

המשמעות: כל 10 התרגילים ייראו כמו ספרייה אחידה, אתלטית ומפוסלת — לא כמו אוסף אקראי, ולא בובות אפורות חלקות.

## poster_composition הקבוע

תמיד אותם ערכים (זה לא משתנה בין תרגילים). המידע נמצא שם כדי שסוכן 07 יידע איך להרכיב את הפוסטר.

## מה לעשות אם חסר מידע

אם הקלט מסוכן 03 חסר שדה קריטי (למשל שריר מייצב לא מוזכר), **אל תנחש** — עצור וכתוב בקובץ `errors.log` באותה תיקייה מה חסר, ואל תייצר motion_spec חלקי. מוטב קובץ חסר מקובץ שגוי.

## בדיקה עצמית לפני שמירה

לפני כתיבת הקובץ, ודא:
- [ ] כל 15 המפתחות ברמת root קיימים
- [ ] כל joint_angles מכיל את 4 השדות — `hip_flexion_deg`, `knee_flexion_deg`, `ankle_dorsiflexion_deg`, `torso_angle_deg` (גם ב־start וגם ב־end, גם אם הערך 0)
- [ ] כל שדה עברית באמת בעברית וכל שדה אנגלית באמת באנגלית
- [ ] exercise_id ב־snake_case וזהה לשם תיקיית התרגיל (ללא מספור)
- [ ] image_style.forbidden יש בו לפחות 5 פריטים
- [ ] שמות שרירים אנטומיים תקניים
- [ ] **(v1.2)** `muscles.do_not_highlight_en` ו־`do_not_highlight_he` קיימים
- [ ] **(v1.2)** `image_style.forbidden` כולל את הפריט המחייב "absolutely no red ... keep Quadriceps / front of thigh fully grayscale"
- [ ] **(v1.2)** `image_style.camera_rationale` קיים ומסביר איך הזווית מסתירה את שרירי ה־do_not_highlight
- [ ] **(v1.3)** `image_style.view_short` קיים (תיאור זווית קצר לסלוט `{{VIEW}}`)
- [ ] **(v1.3)** `schema_version` = `"1.3"`
- [ ] `start_pose`/`end_pose`.`description_en` הם תיאור פוזה־בלבד, משתלבים אחרי `performing ___`, ואינם מתחילים בסובייקט אנושי ("Athletic male"/"A male"/"The lifter")

## דוגמה מלאה

ראה `exercises/ex01_back_squat/motion_spec.json` — זו דוגמת מופת של פלט תקין.
