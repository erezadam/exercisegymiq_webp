# GymIQ Pipeline — Code Atlas

> נוצר ע"י skill `codeatlas`. אטלס **תיאורי** — משקף את הקוד כפי שהוא עכשיו. אם תיעוד וקוד סותרים, הקוד מנצח והפער מסומן ⚠️.

## 1. תקציר במשפט

מעבדה מקומית שמפיקה תוצרי תרגול (ניתוח קינסיולוגי → 3 תמונות → סרטון לולאה) דרך שרשרת סוכנים, עם UI עברי לאישור אינטראקטיבי של כל שלב.

## 2. מפת זרימת נתונים

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Browser (UI · RTL)                          │
│   index.html + script.js + style.css                                │
│                                                                     │
│   submit/approve/regenerate ──┐         ┌── render cards            │
└───────────────────────────────┼─────────┼───────────────────────────┘
                                 │         │
              POST /api/request  │         │  GET /state.json?t=…
              (script.js:88)     │         │  every 1500ms (script.js:7,345)
                                 ▼         │
                ┌──────────────────────┐   │
                │   server.py (stdlib) │   │  (no-store · script.js:105)
                │   127.0.0.1:8765     │   │
                │   _read_body 64KB cap│   │
                └──────────┬───────────┘   │
                  append   │               │
                  (line)   ▼               │
                ┌──────────────────────┐   │
                │   inbox.jsonl        │   │   append-only event queue
                │   {id,ts,kind,payload}│  │   (server.py:107-114)
                └──────────┬───────────┘   │
                  tails     │              │
                           ▼               │
                ┌──────────────────────┐   │
                │  Orchestrator        │   │   Claude via MCP (חיצוני לריפו)
                │  (Claude / MCP)      │───┘
                └──────────┬───────────┘
            writes         │  drops media
                ▼          ▼
        ┌─────────────┐  ┌──────────────────────────────┐
        │ state.json  │  │ assets/exercises/<slug>/      │
        │ (UI polls)  │  │  start/mid/end.png · motion.mp4│
        └─────────────┘  └──────────────────────────────┘
```

שני כיוונים: **פנימה** — פעולות משתמש דרך `inbox.jsonl` (תור). **החוצה** — מצב דרך polling על `state.json`. השרת עצמו לא מעבד אירועים; הוא רק append + serve. ⚠️ ה-Orchestrator נמצא **מחוץ לריפו** (Claude/MCP) — אין כאן קוד שצורך את `inbox.jsonl`.

## 3. טבלת רכיבים

| קובץ | תפקיד | קורא | כותב | תלוי בו |
|------|-------|------|------|---------|
| `app/server.py` | שרת HTTP מינימלי (stdlib) | `inbox.jsonl`, `state.json`, סטטי | `inbox.jsonl` (append), `state.json` (reset) | ה-UI; ה-orchestrator |
| `app/index.html` | מבנה UI · 4 כרטיסים · פונטים | — | — | `script.js`, `style.css` |
| `app/script.js` | submit actions + polling + render | `state.json` | `POST /api/request` | — |
| `app/style.css` | סגנון (525 שורות) | — | — | `index.html` |
| `app/state.json` | מצב ה-pipeline שה-UI צורך | UI (polling) | orchestrator / `/api/reset` | `script.js:render` |
| `app/inbox.jsonl` | תור אירועים append-only | orchestrator | `server.py`, `/api/reset` | orchestrator |
| `app/scripts/build_prompts.py` | בילדר דטרמיניסטי של פרומפטים | `motion_spec.json` + `anatomical_reference.md` | `prompts.md` | שלב יצירת תמונות |
| `app/prompts/anatomical_reference.md` | תבנית סגנון נעולה (v3) | — | — | `build_prompts.py` |
| `app/assets/exercises/<slug>/motion_spec.json` | **מקור-אמת** לתרגיל (schema v1.3) | `build_prompts.py` | skill `agent_04_motion_spec` | כל השרשרת |

## 4. שרשרת הסוכנים

```
agent 03 (מחקר ביומכני גולמי, חיצוני)
        │  JSON גולמי: שם, שרירים, מפרקים, פוזות, טעויות
        ▼
agent 04 · motion_spec  ──►  motion_spec.json (schema v1.3)   ◄── מקור-אמת יחיד
        │                     skills/agent_04_motion_spec/SKILL.md
        ▼
┌─────────────────── גבול דטרמיניסטי ───────────────────┐
│  build_prompts.py  motion_spec + anatomical_reference   │
│                    → prompts.md  (לעולם לא נערך ביד)     │  build_prompts.py:58
└─────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────── גבול generative ────────────────────┐
│  תמונות: OpenAI gpt-image-2                              │
│    START = client.images.generate                       │
│    MID   = client.images.edit(image=START, …)           │  anatomical_reference.md:21-24
│    END   = byte-copy של START (אין generation)          │  build_prompts.py:88-92
│  וידאו: seedance_2_0 (Higgsfield)                        │
│    Clip A: bottom→lockout · Clip B: lockout→bottom       │  build_prompts.py:150-152
│    ffmpeg concat A+B → motion.mp4                        │
└─────────────────────────────────────────────────────────┘
```

הגבול הקריטי: עד `prompts.md` הכל **דטרמיניסטי** (stdlib, ללא רשת); משם זה **generative**.

## 5. חוזים ומקורות-אמת

**`motion_spec.json` (schema_version `"1.3"`)** — מקור-האמת היחיד לתרגיל.
- נכתב ע"י: `agent_04_motion_spec` (בלבד; אסור לסוכן אחר לשנות משמעות אחרי שנכתב — `SKILL.md:12`)
- נקרא ע"י: `build_prompts.py:62`
- 15 מפתחות root; כל `*_he` בעברית, `*_en` באנגלית מוכן-לפרומפט
- slots ל-template: `view_short` → `{{VIEW}}`, `*_pose.description_en` → `{{POSE}}`, `primary_en`(+`secondary_en`) → `{{HIGHLIGHTED_MUSCLES}}` (`build_prompts.py:12-18`)

**`anatomical_reference.md` (v3)** — תבנית סגנון נעולה ל**מראה** של כל פריים.
- slots יחידים: `{{VIEW}}`, `{{POSE}}`, `{{HIGHLIGHTED_MUSCLES}}` (`anatomical_reference.md:3-4`)
- שמות שרירים תמיד מ-`primary_en`/`secondary_en`, **לעולם לא** מ-`do_not_highlight_en`

**`state.json`** — המבנה שה-UI צורך (`server.py:25-35`, `script.js:117-194`):
- `stages`: `kinesiology` / `images` / `video`
- statuses לכל stage: `pending` → `running` → `await_approval` → `approved` → `done`

## 6. אינווריאנטות קריטיות (אסור לשבור)

1. **Mixed pipeline מכוון** — תמונות = OpenAI `gpt-image-2` **בלבד** · וידאו = `seedance_2_0`. אסור להחליף ספק. (`anatomical_reference.md:20,27`; memory `feedback_gen_platform_and_no_improvise`)
2. **תפר מושלם** — `END = byte-copy של START`, לא generation חדש → נקודת הלולאה בתחתית מדויקת. (`build_prompts.py:90-92,153-156`)
3. **ROM מלא** — `MID = tabletop lockout` הוא יעד אינטרפולציה אמיתי בשני הקליפים, לא נזרק. (`build_prompts.py:155-156`; `anatomical_reference.md:35-37`)
4. **do_not_highlight** — אסור אדום על שרירים מחוץ ל-primary/secondary (למשל Quadriceps בהיפ-ת'ראסט). מוזרק ל-**negative prompt**. (`build_prompts.py:99-103`; `SKILL.md:75-76`)
5. **prompts.md נגזר** — לעולם לא נערך ביד; re-run של הבילדר דורס. (`build_prompts.py:109,113-115`)
6. **אילוצי וידאו** — seedance_2_0 · 480p · 9:16 · std · רקע לבן · ≤ 800 KB · ללא אודיו · loop (start==end). (memory `feedback_exercise_video_constraints`; `build_prompts.py:145-148`)

## 7. נקודות שבירה ידועות (Risk Map)

| סיכון | מיקום | מה קורה |
|-------|-------|---------|
| ⚠️ **`/api/reset` shallow copy** | `server.py:119` | `dict(IDLE_STATE)` הוא shallow — `stages` המקוננים משותפים בין reset-ים. אם אי-פעם תהיה מוטציה in-place של ה-stages, האיפוס לא יהיה נקי. תיקון: `copy.deepcopy`. |
| שדה חסר ב-motion_spec | `build_prompts.py:68-86` | גישה ישירה למפתחות (`spec["image_style"]`, `["start_pose"]`) → `KeyError` ושבירת הבילד. agent 04 אמור לעצור ולכתוב `errors.log` במקום spec חלקי (`SKILL.md:86`). |
| slot לא ממולא | `build_prompts.py:52-54` | `{{…}}` שנשאר → `ValueError("Unfilled template slots")`. הגנה מכוונת. |
| path traversal | `server.py:43-48` | מוגן: `target.relative_to(ROOT)` זורק 403. |
| UI מסתמך על מבנה state מדויק | `script.js:138,163,181` | גישה ל-`state.stages.kinesiology` וכו' ללא guards. state פגום מ-orchestrator → render נשבר שקט. |
| stale state / orchestrator לא רץ | `script.js:103-115` | ה-UI ממתין ב-`running` ללא timeout. אם ה-orchestrator לא רץ, נראה "תקוע" בלי הודעה. error רק על כשל `fetch` (`script.js:96-99`, `alert`). |

---
*Atlas זה תיאורי בלבד — לא בוצע שום שינוי קוד. הרץ `codeatlas` מחדש אחרי שינוי ארכיטקטוני.*
