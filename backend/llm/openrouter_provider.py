"""OpenRouter chat completions for the lab's hosted model."""
from __future__ import annotations

import time

import httpx

from config import get_settings
from db.models import LLMResponse
from llm.base import LLMProvider


class OpenRouterProvider(LLMProvider):
    base_url = "https://openrouter.ai/api/v1"

    def __init__(self):
        settings = get_settings()
        self.model = settings.openrouter_model
        self.api_key = settings.openrouter_api_key

    def _headers(self) -> dict[str, str]:
        key = self.api_key.get_secret_value().strip()
        if not key:
            raise ConnectionError("Set OPENROUTER_API_KEY in the backend environment.")
        return {"Authorization": f"Bearer {key}"}

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> LLMResponse:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(120, connect=10)) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self._headers(),
                    json={
                        "model": self.model,
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                        "reasoning": {"effort": "low", "exclude": True},
                    },
                )
        except httpx.RequestError as exc:
            raise ConnectionError("Could not reach OpenRouter. Check the backend's internet connection.") from exc

        try:
            data = response.json()
        except ValueError:
            data = {}
        if not isinstance(data, dict):
            data = {}
        error = data.get("error")
        if not response.is_success or error:
            status = response.status_code
            if response.is_success and isinstance(error, dict):
                status = error.get("code", status)
            messages_by_status = {
                401: "OpenRouter rejected the API key.",
                403: "OpenRouter denied access. Check the key permissions and provider data settings.",
                404: "OpenRouter has no available endpoint for the configured model.",
                429: "OpenRouter's rate limit was reached. Try again later.",
                503: "OpenRouter's model is temporarily unavailable.",
            }
            raise ConnectionError(messages_by_status.get(status, f"OpenRouter request failed (status {status})."))

        choices = data.get("choices")
        choice = choices[0] if isinstance(choices, list) and choices else {}
        message = choice.get("message", {})
        content = message.get("content") if isinstance(message, dict) else None
        if choice.get("finish_reason") == "length":
            raise ConnectionError("OpenRouter reached the output token limit before completing its answer.")
        if not isinstance(content, str) or not content.strip():
            raise ConnectionError("OpenRouter returned no answer. Try again later.")

        return LLMResponse(
            content=content.strip(),
            model=data.get("model") or self.model,
            provider=self.get_provider_name(),
            tokens_used=(data.get("usage") or {}).get("completion_tokens"),
            latency_ms=round((time.perf_counter() - start) * 1000),
        )

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(f"{self.base_url}/key", headers=self._headers())
            return response.is_success
        except (ConnectionError, httpx.RequestError):
            return False

    def get_provider_name(self) -> str:
        return "openrouter"

    def get_model_name(self) -> str:
        return self.model
