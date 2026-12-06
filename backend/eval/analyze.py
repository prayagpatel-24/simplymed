"""Turn the collected runs into the tables for the paper.

    python -m eval.analyze                 (from the backend folder)
    python -m eval.analyze --dry-run       (test on demo output)
    python -m eval.analyze --score-sheet   (after filling in the hand-grading sheet)

Writes to eval/experiment/analysis/:
    summary.md             the main results
    per_case.csv           one row per case
    per_category.csv       kept details by type (dose, warning, ...)
    misses.csv             every missed detail, to audit the answer key
    hand_grading_sheet.csv a random sample to grade by hand, condition hidden
    hand_grading_key.csv   which condition each sheet row came from (do not open while grading)

Cases are the unit of analysis: runs of the same case are averaged first, because they
are not independent of each other.
"""

import argparse
import csv
import json
import math
import random
import statistics as stats
from collections import defaultdict
from pathlib import Path

from app.schemas import CarePlan

from .benchmark import CASES
from .experiment import DATA_DIR, DRY_RUN_DIR, HERE
from .grade import _stated_text, grade

SEED = 20261101
BY_ID = {c["id"]: c for c in CASES}


def load_runs(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def graded(run: dict) -> tuple[dict, dict]:
    case = BY_ID[run["case"]]
    return grade(case, CarePlan.model_validate(run["plan_a"])), grade(case, CarePlan.model_validate(run["plan_b"]))


def sign_test(diffs: list[float]) -> tuple[int, int, float]:
    """Exact two-sided sign test. Returns (cases better, cases worse, p). Ties are dropped."""
    up, down = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
    n = up + down
    if n == 0:
        return 0, 0, 1.0
    tail = sum(math.comb(n, k) for k in range(0, min(up, down) + 1)) / 2**n
    return up, down, min(1.0, 2 * tail)


def bootstrap_ci(values: list[float], reps: int = 10000) -> tuple[float, float]:
    """95% interval for the mean, resampling cases."""
    rng = random.Random(SEED)
    means = sorted(stats.fmean(rng.choices(values, k=len(values))) for _ in range(reps))
    return means[int(0.025 * reps)], means[int(0.975 * reps) - 1]


def confusion(pairs: list[tuple[bool, bool]]) -> dict:
    """pairs of (safety check flagged it, answer key found a miss)."""
    tp = sum(f and m for f, m in pairs)
    fp = sum(f and not m for f, m in pairs)
    fn = sum(not f and m for f, m in pairs)
    tn = sum(not f and not m for f, m in pairs)
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "sensitivity": tp / (tp + fn) if tp + fn else None,
            "specificity": tn / (tn + fp) if tn + fp else None,
            "precision": tp / (tp + fp) if tp + fp else None}


def cohen_kappa(a: list[bool], b: list[bool]) -> float | None:
    n = len(a)
    if not n:
        return None
    observed = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    chance = pa * pb + (1 - pa) * (1 - pb)
    return 1.0 if chance == 1 else (observed - chance) / (1 - chance)


def pct(x: float | None) -> str:
    return "n/a" if x is None else f"{100 * x:.1f}%"


def _table(header: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def _write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def _per_case_rows(ok_runs: list[dict]) -> dict:
    by_case: dict[str, list] = defaultdict(list)
    for run in ok_runs:
        by_case[run["case"]].append(run)
    out = {}
    for case_id, runs in by_case.items():
        pairs = [graded(r) for r in runs]
        out[case_id] = {
            "runs": len(runs),
            "a": stats.fmean(a["retention"] for a, _ in pairs),
            "b": stats.fmean(b["retention"] for _, b in pairs),
            "complete_a": stats.fmean(a["complete"] for a, _ in pairs),
            "complete_b": stats.fmean(b["complete"] for _, b in pairs),
            "meds_a": stats.fmean(a["meds_found"] / a["meds_total"] for a, _ in pairs) if pairs[0][0]["meds_total"] else None,
            "meds_b": stats.fmean(b["meds_found"] / b["meds_total"] for _, b in pairs) if pairs[0][1]["meds_total"] else None,
            "violations_a": stats.fmean(bool(a["violations"]) for a, _ in pairs),
            "violations_b": stats.fmean(bool(b["violations"]) for _, b in pairs),
            "retried": stats.fmean(r["retried"] for r in runs),
            "sd_a": stats.pstdev([a["retention"] for a, _ in pairs]),
        }
    return out


def _group_rows(per_case: dict, key: str) -> list[list]:
    groups = defaultdict(list)
    for cid, row in per_case.items():
        groups[BY_ID[cid][key]].append(row)
    return [[g, len(rows), pct(stats.fmean(r["a"] for r in rows)), pct(stats.fmean(r["b"] for r in rows)),
             pct(stats.fmean(r["retried"] for r in rows))] for g, rows in sorted(groups.items())]


def _categories(ok_runs: list[dict]) -> list[list]:
    counts = defaultdict(lambda: [0, 0, 0])
    for run in ok_runs:
        a, b = graded(run)
        for da, db in zip(a["details"], b["details"]):
            c = counts[da["cat"]]
            c[0] += 1
            c[1] += da["kept"]
            c[2] += db["kept"]
    return [[cat, n, pct(ka / n), pct(kb / n)] for cat, (n, ka, kb) in sorted(counts.items())]


def _misses(ok_runs: list[dict]) -> list[list]:
    rows = []
    for run in ok_runs:
        a, b = graded(run)
        for cond, g in (("A", a), ("B", b)):
            rows += [[run["case"], run["run"], cond, d["med"] or "", d["cat"], d["desc"]] for d in g["details"] if not d["kept"]]
    return rows


def write_sheet(ok_runs: list[dict], out: Path, sample: int) -> int:
    """A blinded sample for hand grading. Half come from runs where the retry changed the answer."""
    rng = random.Random(SEED)
    outputs = []
    for run in ok_runs:
        changed = run["retry_used"]
        outputs.append((run, "A", changed))
        if changed:
            outputs.append((run, "B", changed))
    changed = [o for o in outputs if o[2]]
    plain = [o for o in outputs if not o[2]]
    rng.shuffle(changed)
    rng.shuffle(plain)
    half = min(sample // 2, len(changed))
    chosen = changed[:half] + plain[: sample - half]
    rng.shuffle(chosen)

    sheet, key = [], []
    for i, (run, cond, _) in enumerate(chosen, 1):
        case = BY_ID[run["case"]]
        plan = CarePlan.model_validate(run[f"plan_{cond.lower()}"])
        g = grade(case, plan)
        for j, d in enumerate(g["details"], 1):
            row_id = f"{i:03d}-{j:02d}"
            sheet.append([row_id, f"output {i:03d}", case["text"], _stated_text(plan), d["cat"], d["desc"], "", ""])
            key.append([row_id, run["case"], run["run"], cond, d["kept"]])
    _write_csv(out / "hand_grading_sheet.csv",
               ["row", "output", "original_instructions", "ai_version", "type", "critical_detail", "kept_yes_no", "notes"], sheet)
    _write_csv(out / "hand_grading_key.csv", ["row", "case", "run", "condition", "auto_grade"], key)
    return len(chosen)


def score_sheet(out: Path) -> None:
    with (out / "hand_grading_key.csv").open(encoding="utf-8-sig") as f:
        key = {r["row"]: r for r in csv.DictReader(f)}
    human, auto = [], []
    disagreements = []
    with (out / "hand_grading_sheet.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            answer = r["kept_yes_no"].strip().lower()
            if answer not in ("yes", "no", "y", "n"):
                continue
            h, a = answer.startswith("y"), key[r["row"]]["auto_grade"] == "True"
            human.append(h)
            auto.append(a)
            if h != a:
                disagreements.append([r["row"], key[r["row"]]["case"], r["critical_detail"], "yes" if h else "no", "yes" if a else "no", r["notes"]])
    if not human:
        raise SystemExit("No graded rows yet. Fill in kept_yes_no with yes or no.")
    agree = sum(h == a for h, a in zip(human, auto)) / len(human)
    text = (f"# Hand grading vs automatic grading\n\nRows graded: {len(human)}\n\nAgreement: {pct(agree)}\n\n"
            f"Cohen's kappa: {cohen_kappa(human, auto):.3f}\n\nDisagreements: {len(disagreements)}\n")
    (out / "hand_grading_results.md").write_text(text, encoding="utf-8")
    _write_csv(out / "hand_grading_disagreements.csv", ["row", "case", "detail", "human", "auto", "notes"], disagreements)
    print(text)


def analyze(runs: list[dict], out: Path, sample: int = 20) -> str:
    out.mkdir(parents=True, exist_ok=True)
    ok = [r for r in runs if r["status"] == "ok"]
    if not ok:
        raise SystemExit("No usable runs yet.")
    per_case = _per_case_rows(ok)
    ids = list(per_case)
    a = [per_case[c]["a"] for c in ids]
    b = [per_case[c]["b"] for c in ids]
    diffs = [y - x for x, y in zip(a, b)]
    low, high = bootstrap_ci(diffs)
    up, down, p = sign_test(diffs)

    retried = [r for r in ok if r["retried"]]
    used = [r for r in retried if r["retry_used"]]
    pairs = [graded(r) for r in ok]
    # Does the retry help, judged by the answer key, when it is actually used?
    used_pairs = [graded(r) for r in used]
    used_better = sum(y["kept"] > x["kept"] for x, y in used_pairs)
    used_worse = sum(y["kept"] < x["kept"] for x, y in used_pairs)

    check_a = confusion([(not r["safety_a"]["passed"], not g[0]["complete"]) for r, g in zip(ok, pairs)])
    check_b = confusion([(not r["safety_b"]["passed"], not g[1]["complete"]) for r, g in zip(ok, pairs)])

    grade_orig = stats.fmean(r["readability_a"]["original"]["grade"] for r in ok)
    grade_a = stats.fmean(r["readability_a"]["simplified"]["grade"] for r in ok)
    grade_b = stats.fmean(r["readability_b"]["simplified"]["grade"] for r in ok)
    ease_orig = stats.fmean(r["readability_a"]["original"]["reading_ease"] for r in ok)
    ease_a = stats.fmean(r["readability_a"]["simplified"]["reading_ease"] for r in ok)
    ease_b = stats.fmean(r["readability_b"]["simplified"]["reading_ease"] for r in ok)

    meds_a = [per_case[c]["meds_a"] for c in ids if per_case[c]["meds_a"] is not None]
    meds_b = [per_case[c]["meds_b"] for c in ids if per_case[c]["meds_b"] is not None]
    n_details = sum(len(c["meds"]) + sum(len(m["details"]) for m in c["meds"]) + len(c["general"]) for c in CASES if c["id"] in per_case)
    models = sorted({f'{r["provider"]} / {r["model"]}' for r in ok})
    prompts = sorted({r["prompt_version"] for r in ok})
    dates = sorted(r["timestamp"][:10] for r in ok)

    sections = [
        "# SimplyMed experiment results\n",
        "All cases are synthetic. Condition A is the AI's first answer. Condition B is the final answer "
        "after the safety check and its one corrected retry.\n",
        "## Data\n",
        _table(["Item", "Value"], [
            ["Model", ", ".join(models)], ["Prompt version", ", ".join(prompts)], ["Dates", f"{dates[0]} to {dates[-1]}"],
            ["Cases with data", f"{len(per_case)} of {len(CASES)}"], ["Usable runs", len(ok)],
            ["Runs with unusable answers", len(runs) - len(ok)], ["Critical details in answer key", n_details],
            ["AI calls", sum(r["calls"] for r in ok)],
        ]),
        "\n## Main result: critical details kept (per-case average)\n",
        _table(["Measure", "A: AI alone", "B: with safety layer", "Difference (B - A)"], [
            ["Critical details kept", pct(stats.fmean(a)), pct(stats.fmean(b)), f"{100 * stats.fmean(diffs):+.2f} points"],
            ["Answers with every detail kept", pct(stats.fmean(per_case[c]["complete_a"] for c in ids)), pct(stats.fmean(per_case[c]["complete_b"] for c in ids)), ""],
            ["Medicines listed", pct(stats.fmean(meds_a)) if meds_a else "n/a", pct(stats.fmean(meds_b)) if meds_b else "n/a", ""],
            ["Answers stating something forbidden", pct(stats.fmean(per_case[c]["violations_a"] for c in ids)), pct(stats.fmean(per_case[c]["violations_b"] for c in ids)), ""],
        ]),
        f"\n95% bootstrap interval for the difference: {100 * low:+.2f} to {100 * high:+.2f} points (n = {len(ids)} cases).\n",
        f"Exact sign test: {up} cases improved, {down} got worse, {len(ids) - up - down} tied, p = {p:.4f}.\n",
        "\n## The retry\n",
        _table(["Measure", "Value"], [
            ["Runs where the safety check failed and a retry was sent", f"{len(retried)} of {len(ok)} ({pct(len(retried) / len(ok))})"],
            ["Retries used (fewer serious flags than the first answer)", f"{len(used)} of {len(retried)}"],
            ["Used retries that kept more details, per answer key", f"{used_better} of {len(used)}"],
            ["Used retries that kept fewer details, per answer key", f"{used_worse} of {len(used)}"],
            ["Final answers still showing the warning banner", f"{sum(not r['safety_b']['passed'] for r in ok)} of {len(ok)}"],
        ]),
        "\n## How well the safety check spots problems\n",
        "A positive means the answer key found at least one missed detail. Judged per answer.\n",
        _table(["Measure", "First answers (A)", "Final answers (B)"], [
            ["Caught (true positives)", check_a["tp"], check_b["tp"]],
            ["Missed (false negatives)", check_a["fn"], check_b["fn"]],
            ["False alarms (false positives)", check_a["fp"], check_b["fp"]],
            ["Correctly passed (true negatives)", check_a["tn"], check_b["tn"]],
            ["Sensitivity", pct(check_a["sensitivity"]), pct(check_b["sensitivity"])],
            ["Specificity", pct(check_a["specificity"]), pct(check_b["specificity"])],
            ["Precision", pct(check_a["precision"]), pct(check_b["precision"])],
        ]),
        "\n## Readability (average across runs)\n",
        _table(["Measure", "Original", "A", "B"], [
            ["Flesch-Kincaid grade", f"{grade_orig:.1f}", f"{grade_a:.1f}", f"{grade_b:.1f}"],
            ["Flesch reading ease", f"{ease_orig:.1f}", f"{ease_a:.1f}", f"{ease_b:.1f}"],
        ]),
        "\nThese formulas count word and sentence length only, so abbreviations such as \"PO BID\" score as easy words.\n",
        "\n## By case type\n",
        _table(["Group", "Cases", "A kept", "B kept", "Retry rate"], _group_rows(per_case, "group")),
        "\n## By writing style\n",
        _table(["Style", "Cases", "A kept", "B kept", "Retry rate"], _group_rows(per_case, "style")),
        "\n## By type of detail (all runs)\n",
        _table(["Type", "Checks", "A kept", "B kept"], _categories(ok)),
        "\n## Limits to report\n",
        "- Synthetic cases written with AI help, not reviewed by a clinician unless the paper says otherwise.\n"
        "- The automatic answer key uses text patterns. Check it against the hand-grading results.\n"
        "- One model, one language (English), small sample. No patients were involved, so this says "
        "nothing about whether people understand the output better.\n",
    ]
    text = "\n".join(sections)
    (out / "summary.md").write_text(text, encoding="utf-8")

    _write_csv(out / "per_case.csv",
               ["case", "group", "style", "runs", "kept_a", "kept_b", "difference", "complete_a", "complete_b", "retry_rate", "sd_a_between_runs"],
               [[c, BY_ID[c]["group"], BY_ID[c]["style"], r["runs"], round(r["a"], 4), round(r["b"], 4), round(r["b"] - r["a"], 4),
                 round(r["complete_a"], 3), round(r["complete_b"], 3), round(r["retried"], 3), round(r["sd_a"], 4)] for c, r in per_case.items()])
    _write_csv(out / "per_category.csv", ["type", "checks", "kept_a", "kept_b"], _categories(ok))
    _write_csv(out / "misses.csv", ["case", "run", "condition", "medicine", "type", "detail"], _misses(ok))
    write_sheet(ok, out, sample)
    return text


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--sample", type=int, default=20, help="answers to include in the hand-grading sheet")
    parser.add_argument("--score-sheet", action="store_true", help="compare the filled-in sheet with the automatic grades")
    args = parser.parse_args()

    source = DRY_RUN_DIR if args.dry_run else DATA_DIR
    out = source / "analysis" if args.dry_run else HERE / "analysis"
    if args.score_sheet:
        score_sheet(out)
        return
    path = source / "runs.jsonl"
    if not path.exists():
        raise SystemExit(f"No data yet at {path}. Run: python -m eval.experiment")
    print(analyze(load_runs(path), out, args.sample))


if __name__ == "__main__":
    main()
