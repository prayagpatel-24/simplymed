import asyncio
import json

from app.mock import DEMO_PLAN
from app.pipeline import simplify
from app.providers import BaseProvider, ProviderError
from tests.test_safety import PNEUMONIA

# What a model did in testing: kept one medicine and summarized the rest away.
ONLY_ONE_MEDICINE = {
    "summary": ["You have pneumonia.", "Follow up with your doctor in about a week."],
    "medications": [DEMO_PLAN["medications"][0]],
}


class FakeProvider(BaseProvider):
    name, model = "fake", "fake"

    def __init__(self, *replies):
        self.replies = list(replies)
        self.prompts = []

    async def complete_json(self, system, user):
        self.prompts.append(user)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return json.dumps(reply)


def run(provider):
    return asyncio.run(simplify(PNEUMONIA, "en", provider))


def test_incomplete_answer_is_sent_back_and_fixed():
    provider = FakeProvider(ONLY_ONE_MEDICINE, DEMO_PLAN)
    result = run(provider)
    assert len(provider.prompts) == 2
    assert "500 mg" in provider.prompts[1]  # the AI is told what it dropped
    assert result["safety"]["passed"]
    assert len(result["plan"]["medications"]) == 3


def test_complete_answer_is_not_asked_twice():
    provider = FakeProvider(DEMO_PLAN)
    assert run(provider)["safety"]["passed"]
    assert len(provider.prompts) == 1


def test_second_answer_is_ignored_if_it_is_not_better():
    provider = FakeProvider(ONLY_ONE_MEDICINE, {"summary": ["You have pneumonia."]})
    result = run(provider)
    assert not result["safety"]["passed"]  # the warning banner still shows
    assert len(result["plan"]["medications"]) == 1


def test_first_answer_is_kept_if_the_retry_fails():
    provider = FakeProvider(ONLY_ONE_MEDICINE, ProviderError("busy"))
    result = run(provider)
    assert not result["safety"]["passed"]
    assert len(result["plan"]["medications"]) == 1


# The care plan must come back in the language the patient chose.

GO = "Vaya a la sala de emergencias o llame al 911."
SPANISH = {
    "summary": ["Usted recibió tratamiento por neumonía.", "La neumonía es una infección del pulmón."],
    "warning_signs": [
        {"sign": "Falta de aire en reposo", "action": "call_911", "action_text": GO, "original_text": "SOB at rest"},
        {"sign": "Dolor de pecho", "action": "call_911", "action_text": GO, "original_text": "CP"},
        {"sign": "Confusión", "action": "call_911", "action_text": GO, "original_text": "confusion"},
        {"sign": "Labios azules", "action": "call_911", "action_text": GO, "original_text": "lips turning blue"},
        {"sign": "Fiebre de más de 102.5°F que no baja con medicina", "action": "call_911", "action_text": GO,
         "original_text": "fever >102.5°F that does not respond to meds"},
    ],
}


def test_english_plan_is_flagged_when_spanish_was_asked():
    from app.safety import check_plan, english_sections
    from app.schemas import CarePlan

    english = CarePlan.model_validate(DEMO_PLAN)
    assert {"summary", "medicines", "warning signs"} <= set(english_sections(english))
    report = check_plan(PNEUMONIA, english, "es")
    assert any(i["kind"] == "language" for i in report["issues"])
    assert not any(i["kind"] == "language" for i in check_plan(PNEUMONIA, english, "en")["issues"])
    assert english_sections(CarePlan.model_validate(SPANISH)) == []


def test_english_answer_is_sent_back_for_spanish():
    provider = FakeProvider(DEMO_PLAN, {**DEMO_PLAN, **SPANISH})
    result = asyncio.run(simplify(PNEUMONIA, "es", provider))
    assert "Write every text value in Spanish" in provider.prompts[0]
    assert len(provider.prompts) == 2
    assert "not English" in provider.prompts[1]
    assert result["plan"]["summary"] == SPANISH["summary"]


def test_english_prompt_is_unchanged_by_the_language_fix():
    from app.prompt import build_system_prompt, build_user_message

    assert not build_system_prompt("en").startswith("WRITE YOUR WHOLE ANSWER")
    assert build_system_prompt("es").startswith("WRITE YOUR WHOLE ANSWER IN Spanish")
    assert build_user_message("x") == (
        "Rewrite these clinician-written instructions following all of your rules.\n\n<original>\nx\n</original>"
    )
