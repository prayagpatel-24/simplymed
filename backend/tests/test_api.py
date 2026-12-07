from fastapi.testclient import TestClient

from app import config, main
from app.chat import build_messages
from app.pii import age_label
from app.prompt import build_system_prompt
from app.schemas import CarePlan

client = TestClient(main.app)


def use_mock(monkeypatch):
    monkeypatch.setattr(config, "AI_PROVIDER", "mock")
    main._recent.clear()


def test_summary_string_becomes_one_bullet():
    assert CarePlan.model_validate({"summary": "One idea."}).summary == ["One idea."]
    assert CarePlan.model_validate({"summary": None}).summary == []


def test_age_over_89_is_grouped():
    assert age_label(None) is None
    assert age_label(8) == "8"
    assert age_label(89) == "89"
    assert age_label(90) == age_label(104) == "90 or older"


def test_age_rules_only_when_age_given():
    assert "PATIENT AGE" not in build_system_prompt("en")
    prompt = build_system_prompt("en", "75")
    assert "PATIENT AGE: 75" in prompt
    assert "Never state age-specific doses" in prompt


def test_simplify_returns_age_label(monkeypatch):
    use_mock(monkeypatch)
    r = client.post("/api/simplify", json={"text": "Take aspirin 81 mg daily.", "age": 95})
    assert r.status_code == 200
    assert r.json()["age"] == "90 or older"
    assert isinstance(r.json()["plan"]["summary"], list)


def test_simplify_rejects_impossible_age(monkeypatch):
    use_mock(monkeypatch)
    assert client.post("/api/simplify", json={"text": "Take aspirin 81 mg daily.", "age": 300}).status_code == 422


def test_chat_messages_are_scrubbed_and_start_with_user():
    msgs = build_messages(
        [
            {"role": "assistant", "content": "Hi! How can I help?"},
            {"role": "user", "content": "My number is (555) 123-4567. What does PRN mean?"},
        ],
        plan={"summary": ["You had pneumonia."]},
    )
    assert msgs[0]["role"] == "user"
    assert "555" not in msgs[0]["content"]
    assert "<care_plan>" in msgs[0]["content"]


def test_chat_endpoint_mock(monkeypatch):
    use_mock(monkeypatch)
    r = client.post("/api/chat", json={"messages": [{"role": "user", "content": "How do I save?"}]})
    assert r.status_code == 200
    reply = r.json()["reply"]
    assert reply.startswith("Demo mode") and "- " not in reply


def test_simplify_accepts_new_languages_and_rejects_unknown(monkeypatch):
    use_mock(monkeypatch)
    ok = client.post("/api/simplify", json={"text": "Take aspirin 81 mg daily.", "language": "ar"})
    assert ok.status_code == 200 and ok.json()["language"] == "ar"
    assert client.post("/api/simplify", json={"text": "Take aspirin 81 mg daily.", "language": "xx"}).status_code == 422


def test_prompt_names_the_language():
    assert "OUTPUT LANGUAGE: Haitian Creole" in build_system_prompt("ht")


def test_chat_reply_is_tidied():
    from app.chat import tidy

    raw = "## Saving\n**Tap** the `Save` button.\n\n\n* one\n2) Press *Close*."
    assert tidy(raw) == "Saving\nTap the Save button.\n\n- one\n2. Press Close."
    # Steps, lists and numbers in sentences are left alone.
    assert tidy("1. Tap \"Settings\".\n- Large\nTake 2 tablets.") == "1. Tap \"Settings\".\n- Large\nTake 2 tablets."


def test_helper_uses_the_smaller_groq_model(monkeypatch):
    from app import config
    from app.providers import get_provider

    monkeypatch.setattr(config, "AI_PROVIDER", "groq")
    monkeypatch.setattr(config, "GROQ_API_KEY", "test-key")
    chat = get_provider("chat")
    plan = get_provider()
    assert chat.model == config.GROQ_CHAT_MODEL and chat.reasoning_effort == "low"
    assert plan.model == config.GROQ_MODEL and plan.reasoning_effort is None
