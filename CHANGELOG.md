# Changelog

## Unreleased: a more modern look

- Calmer "clean white" design: white cards with soft shadows, simpler page headers
  (icon, title and one line), a lighter sidebar, and solid or soft-green buttons.
  Every page keeps its own color on its icon and tab.
- A calm check mark replaces the confetti when a care plan is ready.
- Medicines on the care plan sit in a grid; emergency signs stay red and first.
- Arabic layout fixes: sidebar background and no sideways scrolling.
- Account is a circle at the bottom of the side menu; admins open Admin tools from it.
- Settings is a small button beside the account circle and opens in a short pop-up over
  the page (text size, language, saved information), with the page blurred behind it.
  Old `#/settings` links open the pop-up.
- The account circle and Settings are always on screen: on phones they sit beside the
  logo, and on short laptop screens only the list of pages scrolls.
- Language is chosen only in Settings. The menus in the sidebar and on the Simplify
  page are gone; care plans are written in the language chosen there.
- New "Easier to use" switches in Settings: Read aloud (a button on each part of the
  care plan, using only the device's own voices), High contrast, More space between
  words, Bigger buttons, Underline links and Less movement. Plus 12- or 24-hour time.
  These choices are remembered on the device; the Privacy page says so.
- Feedback page redone to match: one question first (five faces from Very hard to
  Very easy), then "Tell us more" opens with tap-to-choose chips, and "About you" is
  folded away. The Send button stays green and says "Pick a rating first" until a
  rating is chosen. What gets saved is unchanged.
- The "Ask the SimplyMed helper" chat is now at the top of the Help page.
- The Help page helper knows the current layout of every page, answers in short plain
  sentences, gives numbered steps for how-to questions, and uses lists only when needed.
  It now runs on a smaller, cheaper model (`GROQ_CHAT_MODEL`, default `openai/gpt-oss-20b`);
  care plans keep the larger model.
- Long page titles (like "Configurações" at the largest text size) wrap on phones
  instead of pushing the page sideways.

## 1.0 (December 2026)

SimplyMed is now a finished tool for real patients, not a research prototype.

**Privacy and safety**

- New **Privacy** and **Terms** pages in plain words, linked from the footer, the input
  page and the sign-up form.
- The "made-up examples only" box is replaced by a consent box: SimplyMed only rewords
  instructions and is not medical advice.
- More personal details are removed before text goes to the AI: names after Mr./Mrs./Ms.,
  more birth-date formats, insurance and member IDs, more record numbers, street addresses.
  Doctors' names, medicines, doses, dates and 911 are kept. New tests in `test_pii.py`.
- The live site uses Groq only. Gemini's free tier is blocked unless `ALLOW_FREE_GEMINI` is set.
- **Delete my account** removes the account and everything saved with it.
- Security headers (Content Security Policy, no framing, no referrer), fonts bundled with
  the site instead of loaded from Google, and `/api/docs` turned off on the live site.
- Error messages are plain words; technical details stay in the server log.

**Languages**

- Fixed: care plans stayed partly in English after switching languages. The AI is now told the
  language at the start, a new safety check flags parts still in English, and it retries once.
- The Calendar, Help, Feedback, Account, Privacy and Terms pages are translated into all
  12 languages. Help instructions always use the real button names.

**Other**

- The reading-level panel is hidden (add `?research=1` to the URL to show it).
- "SimplyMed version 1.0" in the footer.
- The safety layer experiment (`backend/eval/`) is saved with the project.

## Before 1.0

Research prototype tested with made-up examples: My Care Plan, My Medicines, Calendar with
`.ics` download, Help chatbot, Feedback, accounts and admins, 12 languages, text size.
