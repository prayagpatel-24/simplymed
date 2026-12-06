# SimplyMed experiment results

All cases are synthetic. Condition A is the AI's first answer. Condition B is the final answer after the safety check and its one corrected retry.

## Data

| Item | Value |
| --- | --- |
| Model | groq / openai/gpt-oss-120b |
| Prompt version | c9dbba9e39f7 |
| Dates | 2026-11-01 to 2026-11-05 |
| Cases with data | 50 of 50 |
| Usable runs | 150 |
| Runs with unusable answers | 0 |
| Critical details in answer key | 747 |
| AI calls | 208 |

## Main result: critical details kept (per-case average)

| Measure | A: AI alone | B: with safety layer | Difference (B - A) |
| --- | --- | --- | --- |
| Critical details kept | 93.5% | 96.5% | +3.01 points |
| Answers with every detail kept | 73.3% | 80.7% |  |
| Medicines listed | 96.8% | 98.4% |  |
| Answers stating something forbidden | 1.3% | 1.3% |  |

95% bootstrap interval for the difference: +1.33 to +5.19 points (n = 50 cases).

Exact sign test: 15 cases improved, 0 got worse, 35 tied, p = 0.0001.


## The retry

| Measure | Value |
| --- | --- |
| Runs where the safety check failed and a retry was sent | 58 of 150 (38.7%) |
| Retries used (fewer serious flags than the first answer) | 23 of 58 |
| Used retries that kept more details, per answer key | 18 of 23 |
| Used retries that kept fewer details, per answer key | 1 of 23 |
| Final answers still showing the warning banner | 46 of 150 |

## How well the safety check spots problems

A positive means the answer key found at least one missed detail. Judged per answer.

| Measure | First answers (A) | Final answers (B) |
| --- | --- | --- |
| Caught (true positives) | 33 | 19 |
| Missed (false negatives) | 7 | 10 |
| False alarms (false positives) | 25 | 27 |
| Correctly passed (true negatives) | 85 | 94 |
| Sensitivity | 82.5% | 65.5% |
| Specificity | 77.3% | 77.7% |
| Precision | 56.9% | 41.3% |

## Readability (average across runs)

| Measure | Original | A | B |
| --- | --- | --- | --- |
| Flesch-Kincaid grade | 5.2 | 6.1 | 6.0 |
| Flesch reading ease | 67.3 | 63.9 | 64.0 |

These formulas count word and sentence length only, so abbreviations such as "PO BID" score as easy words.


## By case type

| Group | Cases | A kept | B kept | Retry rate |
| --- | --- | --- | --- | --- |
| complex | 17 | 86.4% | 92.7% | 49.0% |
| discharge | 15 | 97.4% | 99.2% | 31.1% |
| label | 15 | 96.5% | 97.5% | 40.0% |
| trap | 3 | 98.8% | 100.0% | 11.1% |

## By writing style

| Style | Cases | A kept | B kept | Retry rate |
| --- | --- | --- | --- | --- |
| full | 10 | 79.2% | 88.3% | 43.3% |
| mixed | 5 | 97.0% | 98.1% | 6.7% |
| shorthand | 35 | 97.1% | 98.6% | 41.9% |

## By type of detail (all runs)

| Type | Checks | A kept | B kept |
| --- | --- | --- | --- |
| as_needed | 81 | 93.8% | 96.3% |
| dose | 258 | 90.3% | 96.5% |
| duration | 42 | 97.6% | 100.0% |
| emergency | 42 | 88.1% | 90.5% |
| follow_up | 69 | 84.1% | 87.0% |
| food | 87 | 90.8% | 95.4% |
| frequency | 315 | 87.6% | 94.6% |
| instruction | 285 | 89.5% | 93.0% |
| medicine | 333 | 91.9% | 95.8% |
| route | 12 | 83.3% | 83.3% |
| schedule | 48 | 87.5% | 91.7% |
| strength | 237 | 90.7% | 95.8% |
| warning | 432 | 89.4% | 92.8% |

## Limits to report

- Synthetic cases written with AI help, not reviewed by a clinician unless the paper says otherwise.
- The automatic answer key uses text patterns. Check it against the hand-grading results.
- One model, one language (English), small sample. No patients were involved, so this says nothing about whether people understand the output better.
