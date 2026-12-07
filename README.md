# SimplyMed

**Version 1.0.** A free tool that turns confusing prescription labels and discharge
instructions into a plain-language **My Care Plan**: medicines, what to do, when to get
help, a checklist, calendar reminders, and questions to ask, with the original words
always one click away. Live at https://simplymed.vercel.app/.

> Not medical advice. SimplyMed only rewords what the care team wrote. Always follow your
> doctor, nurse or pharmacist, and call 911 in an emergency.

What changed in each version is in [CHANGELOG.md](CHANGELOG.md).

## How it works

```
Browser (React)  ->  FastAPI backend  ->  AI model (Groq)
       |                |
       |                |-- 1. removes names, birth dates, phone numbers, emails, record,
       |                |      insurance and Social Security numbers, street addresses;
       |                |      ages 90+ are sent as "90 or older"
       |                |-- 2. asks the AI for a structured care plan (JSON, bullet points)
       |                |-- 3. rule-based safety check: every number, dose, unit,
       |                |      frequency and warning in the original must still be there
       |                '-- 4. before/after reading-level scores (shown only with ?research=1)
       |
       '--> Supabase (optional): sign-in, saved medicines, calendar, age, text size, feedback
```

**Privacy.** Patients may paste their own real instructions, so the app is built for that:

- Before the first care plan, the person ticks a box saying they understand SimplyMed only
  rewords instructions and is not medical advice. The **Privacy** and **Terms** pages (footer,
  input page and sign-up form) explain everything in plain words, in every language.
- The server never saves or logs what the user types, and the AI is only sent the
  de-identified text. Removing personal details is a safety net, not a guarantee, so the
  input page still asks people to leave out names, birth dates and ID numbers.
- Groq may not train on what is sent. Turn on **Zero Data Retention** in the Groq console
  (Settings -> Data Controls): the Privacy page says it is on.
- Gemini's free tier may let Google review what is sent, so it is blocked unless
  `ALLOW_FREE_GEMINI=true`. Use it for local research runs with made-up text only.
- Signed-in people can delete their account and everything saved with it (Account page).
- No analytics or trackers. Fonts are bundled with the site, and `vercel.json` sets a strict
  Content Security Policy and other security headers.

 Signed-in users' medicines, calendar, age and text size are saved in
Supabase, protected by Row Level Security so each person only sees their own. Without an
account, they are kept only in that browser tab and deleted when it closes. The full pasted
text is never saved on a server; a saved medicine keeps only its own original-words excerpt
so the original stays one click away.

**Age.** An optional age (never a birth date) is used only to speak to a caregiver when the
patient is under 18, and to add age-specific *questions to ask* the pharmacist. The AI does
not add age-specific doses, side effects or risks that are not in the original, because the
safety check cannot verify them.

## Pages

- **Simplify**: paste instructions and an optional age, get *My Care Plan*, then choose
  **Save to My Medicines and Calendar** after checking the suggested reminder times.
- **My Medicines**: a table of saved medicines. Edit, remove, show the original words, or add by hand.
- **Calendar**: Month view (tap a day to add, edit or remove) and Week view. Download everything
  as an `.ics` file for Google / Apple / Outlook Calendar.
- **Help**: step-by-step guides, fixes for common errors, and the **SimplyMed helper** chatbot
  (explains the app and words in your care plan; never gives medical advice).
- **Feedback**: one tap on a face for the ease-of-use rating; after that, optional "did it make sense?", which part, comments, and a folded "About you". Saved to Supabase.
- **Settings** (small button beside the account circle at the bottom of the side menu, or at the top beside the logo on phones; opens in a pop-up over the page): text size (enlarges the words, not the layout), language (the only place to change it) and 12- or 24-hour time, "Easier to use" switches (Read aloud, High contrast, More space between words, Bigger buttons, Underline links, Less movement), delete saved data. The display choices are kept on the device (`frontend/src/prefs.jsx`); Read aloud uses only voices built into the device (`frontend/src/speech.js`), so nothing is sent anywhere.
- **Account** (the circle at the bottom of the side menu): sign up (ages 13 and up), sign in, reset password, delete your account, or
  continue without an account.
- **Privacy** and **Terms** (linked from the footer): what is sent where, and the rules of use.
- **Admin** (admins only, from **Admin tools** on the Account page): read and download
  feedback, add or remove admins by email.

## Run it on your computer (Windows / VS Code)

You need Python 3.11+ and Node.js 20+.

**1. Backend** (first terminal):

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env
uvicorn app.main:app --reload
```

**2. Frontend** (second terminal):

```powershell
cd frontend
npm install
copy .env.example .env      # optional: add Supabase values to test accounts
npm run dev
```

Open http://localhost:5173. Without an AI key it runs in **demo mode**: the "Hospital
discharge" example shows a hand-written answer. Without Supabase values it runs in
**guest mode**: no accounts, and nothing is kept after the tab closes.

## Connect the AI model (Groq)

1. Get a key at https://console.groq.com/keys.
2. In the Groq console, **Settings -> Data Controls**, turn on **Zero Data Retention**.
3. In `backend/.env` (never `.env.example`, which is committed), set `AI_PROVIDER=groq`
   and paste the key as `GROQ_API_KEY`.
4. Restart the backend.

Model names change often. If you get a "model not found" error, check Groq's model list and
update `GROQ_MODEL` (default `openai/gpt-oss-120b`, used for care plans) or `GROQ_CHAT_MODEL`
(default `openai/gpt-oss-20b`, a smaller and cheaper model for the Help page helper). People see
a plain "SimplyMed is busy" message; the details are in the server log.

Other settings in `backend/.env`:

- `ALLOW_FREE_GEMINI=true` allows `AI_PROVIDER=gemini` (with `GEMINI_API_KEY` and
  `GEMINI_MODEL`). Local research runs with made-up text only, never on the live site.
- `SHOW_API_DOCS=true` shows the API reference at `/api/docs`. Local development only.

**Paid model later:** add a class to `backend/app/providers.py` with the same
`complete_json` and `complete_text` methods and register it in `get_provider()`.

## Set up accounts (Supabase, free)

1. Create a project at https://supabase.com.
2. **SQL Editor -> New query**, paste all of `supabase/schema.sql`, and press **Run**.
   It is safe to run again. Run it again after updating SimplyMed (version 1.0 added the
   `delete_my_account()` function that the **Delete my account** button needs).
3. **Project Settings -> API**: copy the **Project URL** and the **anon public** key into
   `frontend/.env` as `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` (and into Vercel, below).
4. **Authentication -> URL Configuration**: set **Site URL** to your Vercel address (and add
   `http://localhost:5173` under Redirect URLs) so the email links come back to SimplyMed.
5. Keep **Authentication -> Providers -> Email -> Confirm email** turned on, so nobody can
   sign up with an email they do not own.

### Admins

Admins see an **Admin tools** card on their Account page. It opens the Admin page: all feedback (with a CSV download) and a box to make
another person an admin by email. The database enforces this, not the website.

Make the first admin by hand, once. That person must already have signed up in the app.
In **SQL Editor**, run this with their email:

```sql
insert into public.admins (user_id, email)
select id, lower(email) from auth.users where lower(email) = lower('you@example.com')
on conflict (user_id) do nothing;
```

It should say "1 row". "0 rows" means no account uses that email yet. After that, admins add
(and remove) other admins from the Admin page.

Feedback also appears in **Table Editor -> feedback**, where you can export it to CSV.
Free projects pause after about a week without use; open the dashboard and resume it.

## Deploy (free) on Vercel

The website and the Python API run together on Vercel, so there is one address and no
separate server. The AI key stays in Vercel's settings, never in the website or GitHub.

1. Sign in at https://vercel.com with GitHub and **Add New -> Project**, then import this repo.
   Leave the settings as they are; `vercel.json` sets the build and the `/api` function.
2. Before deploying, open **Environment Variables** and add:
   - `AI_PROVIDER` = `groq`, `GROQ_API_KEY`, and optionally `GROQ_MODEL` and `GROQ_CHAT_MODEL`
   - `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`
   - Do not set `ALLOW_FREE_GEMINI` or `SHOW_API_DOCS` here.
3. **Deploy.** Every push to `main` redeploys. Check `https://<your-app>.vercel.app/api/health`.
4. If you used GitHub Pages before: GitHub repo **Settings -> Pages**, set Source to **None**.

The Content Security Policy in `vercel.json` only allows Supabase at `*.supabase.co`. If you
give Supabase a custom domain, add it to `connect-src` there, or sign-in will stop working.

## Tests and evaluation

```powershell
cd backend
pytest                              # safety check, privacy, language, age and chat tests
python -m eval.run_eval             # runs all cases in eval/cases.json through the AI
python -m eval.run_eval --only warfarin
```

`eval/cases.json` holds made-up test cases, each listing details that **must** appear
in the output, things that must **not** appear anywhere, and (for age cases) things that
must not be **stated** as fact outside the questions. Every run is saved to `eval/results/`.
Rerun it whenever you change `app/prompt.py` and compare.

Add more cases. Aim for 20+, including tricky ones (liquid mL vs mg doses, tapers,
"every 4-6 hours", conflicting instructions, children and adults 75+).

## Research experiment

The research paper behind SimplyMed. It tests whether the safety check and its corrected retry reduce critical omissions.

- **A:** the AI's first answer. **B:** the final answer after the safety layer. Both come
  from one run of the real pipeline, so each case is compared with itself.
- `eval/benchmark.py`: 50 made-up cases, each with an answer key of critical details.
- `eval/grade.py`: scores answers against the key. It shares no code with `app/safety.py`,
  so the check is not used to grade itself.
- `eval/experiment.py`: collects the data. Safe to stop and restart.
- `eval/analyze.py`: makes the tables and a blinded hand-grading sheet.

```powershell
cd backend
python -m eval.experiment                # needs AI_PROVIDER and a real key in .env
python -m eval.analyze                   # writes eval/experiment/analysis/summary.md
python -m eval.analyze --score-sheet     # after filling in hand_grading_sheet.csv
```

`--dry-run` tests the scripts with demo output, saved separately. Never report those numbers.
If you change `app/prompt.py` or `app/safety.py`, start a new data folder: results from
different versions can't be combined.

## Project layout

```
api/index.py           Vercel entry point for the backend
vercel.json            Vercel build + routing
supabase/schema.sql    database tables and privacy rules (paste into Supabase)
backend/
  app/main.py          API routes (/api/simplify, /api/chat), rate limit
  app/prompt.py        AI instructions (where most tuning happens)
  app/chat.py          Help page chatbot instructions and guardrails
  app/schemas.py       the structured care plan the AI must return
  app/safety.py        rule-based check that no critical detail was lost
  app/pii.py           removes personal details; groups ages 90+ (tests in tests/test_pii.py)
  app/readability.py   Flesch-Kincaid before/after scores
  app/providers.py     Groq, demo mode (Gemini for local research only)
  eval/                test cases and evaluation runner
  tests/               unit tests
frontend/
  src/components/      pages, care plan, medicines table, calendar, help, ...
  src/store.jsx        saved medicines/calendar/profile (Supabase or this tab)
  src/auth.jsx         sign in / sign up / password reset
  src/ics.js           calendar file builder
  src/i18n/            text for the 12 languages
  src/styles.css       "clean white" sage and gold theme, with a color per tab
```

## Next steps

- [ ] Share version 1.0 with physicians; review their feedback in Supabase
- [ ] Have fluent readers check each translation, then remove its "test version" note
- [ ] Grow `eval/cases.json` to 20+ cases
- [ ] Live calendar sync (Google Calendar API); the `.ics` download covers the demo
- [ ] "Family Echo" caregiver view (accounts now exist, so this is possible)
