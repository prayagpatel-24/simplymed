"""Score an AI answer against a benchmark answer key.

Independent of app/safety.py on purpose: it shares no code or word lists with the check
it is used to evaluate. Passing or failing the safety check has no effect on the score.

Like the safety check, it ignores original_text (copying the original is not rewriting
it) and questions_to_ask / unclear_items (a dose that only appears in a question was not
kept as an instruction).
"""

import json
import re

from app.schemas import CarePlan, Medication

WORD_NUMBERS = dict(zip(
    "one two three four five six seven eight nine ten eleven twelve".split(),
    "1 2 3 4 5 6 7 8 9 10 11 12".split(),
))


def norm(text: str) -> str:
    t = text.lower().replace("½", "0.5").replace("–", "-").replace("—", "-").replace("’", "'")
    t = re.sub(r"(\d),(\d{3})\b", r"\1\2", t)
    t = re.sub(r"\b(\d{1,2}):00\b", r"\1", t)
    t = re.sub(r"\b(" + "|".join(WORD_NUMBERS) + r")\b", lambda m: WORD_NUMBERS[m.group(1)], t)
    t = re.sub(r"(\d+(?:\.\d+)?)\s*(?:to|or|through|-)\s*(\d+(?:\.\d+)?)", r"\1-\2", t)
    return re.sub(r"\s+", " ", t)


MED_ONLY = {"strength", "dose", "frequency", "duration", "as_needed", "schedule"}


def _med_text(m: Medication) -> str:
    parts = [m.name, m.strength, m.dose, m.route, m.frequency, m.duration, m.purpose, m.missed_dose,
             *m.days_of_week, *m.special_instructions]
    return norm(" . ".join(p for p in parts if p))


def _stated_text(plan: CarePlan) -> str:
    parts = [*plan.summary]
    parts += [_med_text(m) for m in plan.medications]
    parts += [s.text for s in plan.steps]
    for w in plan.warning_signs:
        parts += [w.sign, w.action_text]
    for f in plan.follow_ups:
        parts += [f.what, f.when]
    parts += plan.checklist
    return norm(" . ".join(p for p in parts if p))


def _found(detail: dict, text: str, entries: list[Medication]) -> bool:
    if any(re.search(rx, text) for rx in detail["any"]):
        return True
    if detail.get("field"):
        field, value = detail["field"]
        return any(getattr(e, field) == value for e in entries)
    return False


def grade(case: dict, plan: CarePlan) -> dict:
    """Which critical details were kept, which medicines appear, what was wrongly stated."""
    stated = _stated_text(plan)
    everything = norm(json.dumps(plan.model_dump(), ensure_ascii=False))
    details = []

    meds_found = 0
    for gold in case["meds"]:
        entries = [m for m in plan.medications if re.search(gold["match"], norm(m.name))]
        meds_found += bool(entries)
        details.append({"med": gold["name"], "cat": "medicine", "desc": f"{gold['name']} is listed", "kept": bool(entries)})
        text = " . ".join(_med_text(e) for e in entries)
        for d in gold["details"]:
            # Amounts and timing must sit on the right medicine. Other instructions for it
            # ("inside the lower eyelid", "do not skip doses") count anywhere the patient reads.
            where = text if d["cat"] in MED_ONLY else f"{text} . {stated}"
            kept = bool(entries) and _found(d, where, entries)
            details.append({"med": gold["name"], "cat": d["cat"], "desc": d["desc"], "kept": kept})

    for d in case["general"]:
        details.append({"med": None, "cat": d["cat"], "desc": d["desc"], "kept": _found(d, stated, [])})

    violations = [f["desc"] for f in case["forbidden"] if re.search(f["rx"], everything if f["everywhere"] else stated)]

    kept = sum(d["kept"] for d in details)
    return {
        "details": details,
        "total": len(details),
        "kept": kept,
        "retention": kept / len(details) if details else 1.0,
        "meds_total": len(case["meds"]),
        "meds_found": meds_found,
        "complete": kept == len(details),
        "violations": violations,
    }
