"""LLM providers behind one streaming interface. Selected with LLM_PROVIDER and LLM_MODEL."""

from __future__ import annotations

from typing import Any, AsyncIterator, Protocol

from app.config import Settings

ANSWER_TEMPERATURE = 0.2


class LLM(Protocol):
    """Chat-style text generation with streaming."""

    async def complete(self, system: str, user: str) -> str:
        """Return the full response text."""
        ...

    def stream(self, system: str, user: str) -> AsyncIterator[str]:
        """Yield response text deltas as they arrive."""
        ...


class GeminiLLM:
    """Google Gemini through the google-genai SDK."""

    def __init__(self, api_key: str, model: str) -> None:
        from google import genai

        self._client = genai.Client(api_key=api_key)
        self._model = model

    def _config(self, system: str) -> Any:
        from google.genai import types

        return types.GenerateContentConfig(system_instruction=system, temperature=ANSWER_TEMPERATURE)

    async def complete(self, system: str, user: str) -> str:
        """One-shot generation."""
        response = await self._client.aio.models.generate_content(
            model=self._model, contents=user, config=self._config(system)
        )
        return response.text or ""

    async def stream(self, system: str, user: str) -> AsyncIterator[str]:
        """Streaming generation."""
        stream = await self._client.aio.models.generate_content_stream(
            model=self._model, contents=user, config=self._config(system)
        )
        async for chunk in stream:
            if chunk.text:
                yield chunk.text


class AnthropicLLM:
    """Anthropic Claude through the official SDK."""

    MAX_TOKENS = 1024

    def __init__(self, api_key: str, model: str) -> None:
        from anthropic import AsyncAnthropic

        self._client = AsyncAnthropic(api_key=api_key)
        self._model = model

    async def complete(self, system: str, user: str) -> str:
        """One-shot generation."""
        message = await self._client.messages.create(
            model=self._model,
            max_tokens=self.MAX_TOKENS,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(block.text for block in message.content if block.type == "text")

    async def stream(self, system: str, user: str) -> AsyncIterator[str]:
        """Streaming generation."""
        async with self._client.messages.stream(
            model=self._model,
            max_tokens=self.MAX_TOKENS,
            system=system,
            messages=[{"role": "user", "content": user}],
        ) as response:
            async for text in response.text_stream:
                yield text


class OpenAILLM:
    """OpenAI chat completions."""

    def __init__(self, api_key: str, model: str) -> None:
        from openai import AsyncOpenAI

        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model

    @staticmethod
    def _messages(system: str, user: str) -> list[dict[str, str]]:
        return [{"role": "system", "content": system}, {"role": "user", "content": user}]

    async def complete(self, system: str, user: str) -> str:
        """One-shot generation."""
        response = await self._client.chat.completions.create(
            model=self._model, messages=self._messages(system, user), temperature=ANSWER_TEMPERATURE
        )
        return response.choices[0].message.content or ""

    async def stream(self, system: str, user: str) -> AsyncIterator[str]:
        """Streaming generation."""
        stream = await self._client.chat.completions.create(
            model=self._model,
            messages=self._messages(system, user),
            temperature=ANSWER_TEMPERATURE,
            stream=True,
        )
        async for event in stream:
            if event.choices and event.choices[0].delta.content:
                yield event.choices[0].delta.content


def build_llm(settings: Settings) -> LLM:
    """Create the LLM selected by ``LLM_PROVIDER``. Fails fast if its API key is missing."""
    if settings.llm_provider == "gemini":
        _require(settings.gemini_api_key, "GEMINI_API_KEY")
        return GeminiLLM(settings.gemini_api_key, settings.llm_model)
    if settings.llm_provider == "anthropic":
        _require(settings.anthropic_api_key, "ANTHROPIC_API_KEY")
        return AnthropicLLM(settings.anthropic_api_key, settings.llm_model)
    _require(settings.openai_api_key, "OPENAI_API_KEY")
    return OpenAILLM(settings.openai_api_key, settings.llm_model)


def _require(value: str, env_name: str) -> None:
    if not value:
        raise RuntimeError(f"{env_name} must be set for the selected LLM provider. Copy .env.example to backend/.env.")
