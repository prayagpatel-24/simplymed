"""AI providers. Switch between them with AI_PROVIDER in backend/.env.

Production uses Groq: its contract forbids training on what we send, and Zero Data
Retention is turned on in the Groq console. Gemini's free tier is blocked unless
ALLOW_FREE_GEMINI is set, because Google may review free-tier data.

To add a paid provider later (Claude, OpenAI, ...), add a class with the same
`complete_json(system, user) -> str` and `complete_text(system, messages) -> str`
methods and register it in get_provider().
"""

import asyncio
import logging

import httpx

from . import config
from .mock import build_mock_response

log = logging.getLogger("simplymed.providers")


class ProviderError(Exception):
    """A problem talking to the AI. The message is safe to show to users."""


class BaseProvider:
    name = "base"
    model = ""

    async def complete_json(self, system: str, user: str) -> str:
        raise NotImplementedError

    async def complete_text(self, system: str, messages: list[dict]) -> str:
        """A plain-text chat reply. messages: [{"role": "user" | "assistant", "content": str}]"""
        raise NotImplementedError


class GeminiProvider(BaseProvider):
    name = "gemini"
    URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model

    async def complete_json(self, system: str, user: str) -> str:
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
        }
        return await self._generate(body)

    async def complete_text(self, system: str, messages: list[dict]) -> str:
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [
                {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
                for m in messages
            ],
            "generationConfig": {"temperature": 0.2},
        }
        return await self._generate(body)

    async def _generate(self, body: dict) -> str:
        r = await _post(self.URL.format(model=self.model), {"x-goog-api-key": self.api_key}, body)
        _raise_for_status(r, "Gemini")
        try:
            return r.json()["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, ValueError):
            raise ProviderError("The AI did not return an answer. Please try again.")


class GroqProvider(BaseProvider):
    name = "groq"
    URL = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self, api_key: str, model: str, reasoning_effort: str | None = None):
        self.api_key = api_key
        self.model = model
        # gpt-oss models think before answering. "low" is quicker and uses fewer tokens.
        self.reasoning_effort = reasoning_effort if model.startswith("openai/gpt-oss") else None

    async def complete_json(self, system: str, user: str) -> str:
        body = {
            "model": self.model,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        return await self._chat(body)

    async def complete_text(self, system: str, messages: list[dict]) -> str:
        body = {
            "model": self.model,
            "temperature": 0.2,
            "messages": [{"role": "system", "content": system}, *messages],
        }
        if self.reasoning_effort:
            body["reasoning_effort"] = self.reasoning_effort
        return await self._chat(body)

    async def _chat(self, body: dict) -> str:
        r = await _post(self.URL, {"Authorization": f"Bearer {self.api_key}"}, body)
        _raise_for_status(r, "Groq")
        try:
            return r.json()["choices"][0]["message"]["content"]
        except (KeyError, IndexError, ValueError):
            raise ProviderError("The AI did not return an answer. Please try again.")


class MockProvider(BaseProvider):
    """No AI at all. Lets you build and test the website without a key."""

    name = "mock"
    model = "demo"

    async def complete_json(self, system: str, user: str) -> str:
        return build_mock_response(user)

    async def complete_text(self, system: str, messages: list[dict]) -> str:
        return (
            "Demo mode: no AI is connected, so I can't answer questions yet. "
            'The "How to..." guides on this page can help. '
            "For questions about your medicines, ask your pharmacist or doctor."
        )


# "Busy right now" answers from free tiers. Worth a couple of quick retries.
_BUSY = (500, 502, 503, 504)
_RETRY_DELAYS = (2, 5)


async def _post(url: str, headers: dict, body: dict) -> httpx.Response:
    async with httpx.AsyncClient(timeout=90) as client:
        for delay in (*_RETRY_DELAYS, None):
            r = await client.post(url, headers=headers, json=body)
            if r.status_code not in _BUSY or delay is None:
                return r
            log.warning("AI busy (%s), retrying in %ss", r.status_code, delay)
            await asyncio.sleep(delay)


def _raise_for_status(r: httpx.Response, label: str) -> None:
    # Details for the developer go to the server log (status and the provider's error only,
    # never the patient text). Messages for the patient stay short and plain.
    if r.status_code < 400:
        return
    log.error("%s error %s: %s", label, r.status_code, r.text[:500])
    if r.status_code == 429:
        raise ProviderError("SimplyMed is very busy right now. Please wait a minute and try again.")
    if r.status_code in (401, 403):
        log.error("%s refused the API key. Check the key in backend/.env or the Vercel environment settings.", label)
        raise ProviderError("SimplyMed cannot reach its AI service right now. Please try again later.")
    if r.status_code in _BUSY:
        raise ProviderError("The AI service is busy right now. Please try again in a minute.")
    raise ProviderError(f"The AI service returned an error ({r.status_code}). Please try again.")


def get_provider(task: str = "plan") -> BaseProvider:
    """task: "plan" for care plans, "chat" for the Help page helper (a smaller model on Groq)."""
    if config.AI_PROVIDER == "gemini":
        if not config.ALLOW_FREE_GEMINI:
            log.error("AI_PROVIDER=gemini is blocked. Gemini's free tier may keep what is sent, so it is "
                      "for local research only. Set ALLOW_FREE_GEMINI=true in backend/.env to use it there.")
            raise ProviderError("SimplyMed is not set up correctly. Please try again later.")
        if not config.GEMINI_API_KEY:
            log.error("GEMINI_API_KEY is not set (backend/.env or the hosting environment settings).")
            raise ProviderError("SimplyMed is not set up correctly. Please try again later.")
        return GeminiProvider(config.GEMINI_API_KEY, config.GEMINI_MODEL)
    if config.AI_PROVIDER == "groq":
        if not config.GROQ_API_KEY:
            log.error("GROQ_API_KEY is not set (backend/.env or the hosting environment settings).")
            raise ProviderError("SimplyMed is not set up correctly. Please try again later.")
        if task == "chat":
            return GroqProvider(config.GROQ_API_KEY, config.GROQ_CHAT_MODEL, reasoning_effort="low")
        return GroqProvider(config.GROQ_API_KEY, config.GROQ_MODEL)
    return MockProvider()
