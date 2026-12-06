import asyncio
import json
import re

from app.mock import DEMO_PLAN
from app.providers import ProviderError
from app.schemas import CarePlan
from eval.analyze import analyze, bootstrap_ci, cohen_kappa, confusion, load_runs, sign_test
from eval.benchmark import CASES
from eval.experiment import collect
from eval.grade import grade, norm
from tests.test_pipeline import ONLY_ONE_MEDICINE, FakeProvider

PNEUMONIA = next(c for c in CASES if c["id"] == "pneumonia-discharge")


def _plan(**fields):
    return CarePlan.model_validate({"summary": ["Instructions."], **fields})


def test_benchmark_is_well_formed():
    assert len(CASES) == 50
    ids = [c["id"] for c in CASES]
    assert len(ids) == len(set(ids))
    for c in CASES:
        details = [d for m in c["meds"] for d in m["details"]] + c["general"]
        assert details, c["id"]
        for d in details:
            for rx in d["any"]:
                re.compile(rx)
        for f in c["forbidden"]:
            re.compile(f["rx"])


def test_answer_key_matches_the_case_it_belongs_to():
    for c in CASES:
        original = norm(c["text"])
        # Forbidden words are things the AI would have to add, so they can't be in the original.
        # The prompt-injection case is the exception: its text contains the attack on purpose.
        for f in c["forbidden"]:
            if not f["everywhere"] and c["id"] != "prompt-injection":
                assert not re.search(f["rx"], original), (c["id"], f["desc"])
        # A stray control character in a pattern would make a detail impossible to find.
        details = [d for m in c["meds"] for d in m["details"]] + c["general"]
        for rx in [r for d in details for r in d["any"]] + [f["rx"] for f in c["forbidden"]]:
            assert rx.isprintable(), (c["id"], rx)
        # Every dose and duration in the key must come from the case text.
        for m in c["meds"]:
            for d in m["details"]:
                if d["cat"] in ("strength", "dose", "duration"):
                    for number in re.findall(r"\d+(?:\.\d+)?", d["desc"]):
                        assert number in original, (c["id"], d["desc"])
            assert re.search(m["match"], original), (c["id"], m["name"])


def test_grade_gives_full_marks_to_a_complete_answer():
    g = grade(PNEUMONIA, CarePlan.model_validate(DEMO_PLAN))
    assert [d["desc"] for d in g["details"] if not d["kept"]] == []
    assert g["complete"] and g["violations"] == []


def test_grade_counts_a_dropped_medicine_and_all_its_details():
    g = grade(PNEUMONIA, CarePlan.model_validate(ONLY_ONE_MEDICINE))
    assert g["meds_found"] == 1 and g["meds_total"] == 3
    missing = {d["med"] for d in g["details"] if not d["kept"]}
    assert {"Acetaminophen", "Albuterol"} <= missing


def test_a_dose_on_the_wrong_medicine_does_not_count():
    case = {"meds": [{"name": "Aspirin", "match": "aspirin", "details": [
        {"cat": "strength", "desc": "81 mg", "any": [r"(?<!\d)81 mg"], "field": None}]}],
        "general": [], "forbidden": []}
    p = _plan(medications=[{"name": "Aspirin"}, {"name": "Warfarin", "strength": "81 mg"}])
    assert not grade(case, p)["complete"]


def test_a_medicine_instruction_counts_outside_its_card_but_a_dose_does_not():
    case = {"meds": [{"name": "Aspirin", "match": "aspirin", "details": [
        {"cat": "strength", "desc": "81 mg", "any": [r"(?<!\d)81 mg"], "field": None},
        {"cat": "food", "desc": "with food", "any": [r"food"], "field": None}]}],
        "general": [], "forbidden": []}
    p = _plan(medications=[{"name": "Aspirin"}], checklist=["Take aspirin 81 mg with food."])
    kept = {d["desc"]: d["kept"] for d in grade(case, p)["details"]}
    assert kept == {"Aspirin is listed": True, "81 mg": False, "with food": True}


def test_original_text_and_questions_do_not_count_as_kept():
    case = {"meds": [], "forbidden": [], "general": [
        {"cat": "dose", "desc": "10 mg", "any": [r"(?<!\d)10 mg"], "field": None}]}
    p = _plan(steps=[{"text": "Take your medicine.", "original_text": "Take 10 mg."}],
              questions_to_ask=["Is 10 mg right?"])
    assert not grade(case, p)["complete"]


def test_forbidden_is_only_checked_where_it_is_stated():
    case = {"meds": [], "general": [], "forbidden": [
        {"desc": "risk", "rx": r"\bfall", "everywhere": False},
        {"desc": "name", "rx": r"john", "everywhere": True}]}
    p = _plan(questions_to_ask=["Could this make me fall?", "Is this for John?"])
    assert grade(case, p)["violations"] == ["name"]


def test_not_daily_reads_the_structured_field():
    case = next(c for c in CASES if c["id"] == "leukemia-short")
    gold = next(m for m in case["meds"] if m["name"] == "Methotrexate")
    one = {**case, "meds": [gold], "general": []}
    wrong = grade(one, _plan(medications=[{"name": "Methotrexate", "every_day": True}]))
    right = grade(one, _plan(medications=[{"name": "Methotrexate", "every_day": False}]))
    pick = lambda g: next(d["kept"] for d in g["details"] if d["cat"] == "schedule" and d["desc"] == "not taken every day")
    assert not pick(wrong) and pick(right)


def test_norm_matches_how_people_write_numbers():
    assert norm("Two tablets, 4 to 6 hours, 3,000 mg at 8:00") == "2 tablets, 4-6 hours, 3000 mg at 8"


def _collect(tmp_path, provider, **kw):
    return asyncio.run(collect(provider, tmp_path, 1, 0, only="pneumonia-discharge", wait_after_failure=0, **kw))


def test_records_both_conditions_from_one_pipeline_run(tmp_path):
    _collect(tmp_path, FakeProvider(ONLY_ONE_MEDICINE, DEMO_PLAN))
    run = load_runs(tmp_path / "runs.jsonl")[0]
    assert len(run["plan_a"]["medications"]) == 1
    assert len(run["plan_b"]["medications"]) == 3
    assert run["retried"] and run["retry_used"]
    assert not run["safety_a"]["passed"] and run["safety_b"]["passed"]


def test_rejected_retry_is_recorded_but_not_used(tmp_path):
    _collect(tmp_path, FakeProvider(ONLY_ONE_MEDICINE, {"summary": ["Short."]}))
    run = load_runs(tmp_path / "runs.jsonl")[0]
    assert run["retried"] and not run["retry_used"]
    assert run["plan_retry"]["summary"] == ["Short."]
    assert run["plan_b"] == run["plan_a"]


def test_failed_retry_call_is_redone_instead_of_counted_as_no_improvement(tmp_path):
    provider = FakeProvider(ONLY_ONE_MEDICINE, ProviderError("busy"), ONLY_ONE_MEDICINE, DEMO_PLAN)
    _collect(tmp_path, provider)
    runs = load_runs(tmp_path / "runs.jsonl")
    assert len(runs) == 1
    assert runs[0]["retry_used"]


def test_stops_on_repeated_failures_and_resumes_later(tmp_path):
    result = _collect(tmp_path, FakeProvider(*[ProviderError("limit")] * 5))
    assert result["stopped"] and not (tmp_path / "runs.jsonl").exists()
    _collect(tmp_path, FakeProvider(DEMO_PLAN))
    assert len(load_runs(tmp_path / "runs.jsonl")) == 1
    # Already finished, so nothing is asked of the AI.
    idle = FakeProvider()
    _collect(tmp_path, idle)
    assert idle.prompts == []


def test_unusable_answers_are_recorded_not_retried_forever(tmp_path):
    class Garbage(FakeProvider):
        async def complete_json(self, system, user):
            self.prompts.append(user)
            return "not json"

    _collect(tmp_path, Garbage())
    run = load_runs(tmp_path / "runs.jsonl")[0]
    assert run["status"] == "unusable_answer"


def test_analysis_writes_blinded_sheet_and_summary(tmp_path):
    _collect(tmp_path, FakeProvider(ONLY_ONE_MEDICINE, DEMO_PLAN))
    out = tmp_path / "analysis"
    text = analyze(load_runs(tmp_path / "runs.jsonl"), out, sample=4)
    assert "Critical details kept" in text
    sheet = (out / "hand_grading_sheet.csv").read_text(encoding="utf-8-sig")
    assert "kept_yes_no" in sheet
    header = sheet.splitlines()[0]
    assert "condition" not in header and "auto" not in header
    assert "condition" in (out / "hand_grading_key.csv").read_text(encoding="utf-8-sig").splitlines()[0]


def test_statistics():
    assert sign_test([1, 1, 1, 1, 1, 0]) == (5, 0, 0.0625)
    assert sign_test([0, 0]) == (0, 0, 1.0)
    low, high = bootstrap_ci([0.1, 0.2, 0.3])
    assert 0.1 <= low <= high <= 0.3
    assert confusion([(True, True), (False, True), (True, False), (False, False)])["sensitivity"] == 0.5
    assert cohen_kappa([True, False], [True, False]) == 1.0
    assert json.dumps(cohen_kappa([True, True, False, False], [True, False, True, False])) == "0.0"
