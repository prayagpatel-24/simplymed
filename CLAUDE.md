# SimplyMed: notes for Claude Code

SimplyMed 1.0: a free, live tool (https://simplymed.vercel.app/) that rewrites clinician-written
medical instructions into plain language for patients with low health literacy, especially
adults 65+. Real patients paste their own instructions, so treat every input as real health
information. Physicians will review it next. See README.md for setup and CHANGELOG.md for versions.

Stack: React + Vite frontend (`frontend/`), FastAPI backend (`backend/`), Groq behind
`backend/app/providers.py`. `AI_PROVIDER=mock` runs with no key. Gemini's free tier is refused
unless `ALLOW_FREE_GEMINI` is set (local research runs only, never production).
Hosted on Vercel (`vercel.json`, `api/index.py`); accounts and saved data in Supabase
(`supabase/schema.sql`). Without Supabase settings the app runs in guest mode.

## Safety rules: do not weaken these

- The tool only rewords and reorganizes. It never diagnoses, recommends treatment,
  changes doses, or invents missed-dose advice, schedules, or purposes.
- Every number, unit, frequency, "as needed" instruction, warning and emergency sign
  must be kept. `backend/app/safety.py` enforces this; if you change the prompt or
  schema, keep the check working and run `pytest` and `python -m eval.run_eval`.
- The original text must always be viewable next to the simplified version.
- Never log, store, or send the pasted instructions anywhere except the configured AI
  provider. `backend/app/pii.py` removes personal details first; keep `backend/tests/test_pii.py`
  passing, including the tests that medicine names, doses, dates and 911 are kept. The server keeps nothing. What the user chooses to save (My Medicines, including
  each medicine's original-words excerpt, Calendar, age, text size) goes to Supabase when signed in, protected by Row Level Security, or to the
  tab's sessionStorage as a guest (`frontend/src/store.jsx`). Feedback goes to Supabase.
  No analytics or third-party trackers. "Email my care plan" is a `mailto:` link that opens the
  person's own email app; the server never sends or sees email. Keep it that way.
- The Privacy and Terms pages (`privacy.sections`, `terms.sections` in `en.js`) describe exactly
  what happens to data. If you change where data goes, what is stored, or the AI provider or its
  settings, update those pages in the same change. Don't add third-party scripts, fonts or
  requests: the Content Security Policy in `vercel.json` blocks them.
- The Help page helper knows the site from `APP_GUIDE` in `backend/app/chat.py`. When a page,
  button or label changes, update it there too. It writes plain text: numbered steps for how-tos,
  "- " lists only for 3+ separate items, no markdown (`tidy()` removes any that slips through).
- Error messages people see are plain words. Technical details go to the server log only.
- People under 13 must not create accounts (Terms page). "Delete my account"
  (`delete_my_account()` in `supabase/schema.sql`) must keep removing everything they saved.
- Medicines taken weekly or on some days (`every_day: false`, `days_of_week`) must never get daily
  reminders. `safety.py` (check 8) and `takenEveryDay()` in `frontend/src/schedule.js` both guard this.
- Age, never a birth date. Ages 90+ are sent as "90 or older". Age may only change wording
  (caregiver voice for under 18) and add questions to ask; the AI must not state age-specific
  doses, side effects or risks that are not in the original.
- The Help chatbot (`backend/app/chat.py`) explains the app and the user's own care plan only.
  It never diagnoses or gives dosing advice, and it points to 911 for emergencies.
- Admin access (reading feedback, adding admins) is enforced in the database by `is_admin()`,
  `grant_admin()` and Row Level Security in `supabase/schema.sql`. The "Admin tools" link on
  the Account page is only a convenience; never rely on hiding it. Do not put admin emails in the repo.
- Reminder times are suggestions the user confirms; the app never decides a schedule.
- Only synthetic example data in the repo, including tests and eval cases.
- The reading-level panel is for research only and shows only with `?research=1` in the URL.

## Accessibility requirements

Large base text (18px) with a text-size control that enlarges text (font sizes in `em`, layout in `rem`), contrast of at least 4.5:1 (gold is
for accents only, never body text), semantic HTML with labeled controls, text-labeled
buttons rather than icon-only ones (icons only beside a label), a simple linear layout, and
urgent warnings at the top. AI answers are short bullet points at a 5th-grade level.

## Languages

UI text lives in `frontend/src/i18n/<code>.js` (English in `en.js`; missing keys fall back to it).
Add a language in three places: a file there, `LANGUAGES` in `frontend/src/i18n/index.jsx`, and
`LANGUAGES` in `backend/app/prompt.py`. Non-English text is a test version until a fluent reader
checks it; the Privacy and Terms pages say the English version is the official one. Every page
is translated except Admin, which only admins see. Text that names a button uses `[[key]]`
markers (for example `[[input.submit]]`), filled in by `fillLabels()` from
`frontend/src/i18n/index.jsx`, so instructions always match the real button labels.
For non-English plans, `safety.py` (check 9) flags parts still in English and the pipeline
retries once. The English prompt must not change when you edit non-English instructions.
