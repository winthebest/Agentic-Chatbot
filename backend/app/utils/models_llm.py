import asyncio
from typing import Any, Dict, List

import httpx

from app.utils.settings import Settings


class LLMProviderError(RuntimeError):
    """Domain-specific error raised when an LLM provider fails."""


class LLMClient:
    """Thin wrapper around different LLM providers."""

    def __init__(self, settings: Settings):
        self.settings = settings

    async def generate_response(
        self, prompt: str, history: List[Dict[str, str]] | None = None
    ) -> str:
        provider = self.settings.llm_provider.lower()
        if provider == "ollama":
            return await self._call_ollama(prompt, history or [])
        if provider == "gemini":
            return await self._call_gemini(prompt, history or [])
        raise LLMProviderError(f"Unsupported LLM provider: {self.settings.llm_provider}")

    async def _call_ollama(self, prompt: str, history: List[Dict[str, str]]) -> str:
        payload = {
            "model": self.settings.ollama_model,
            "messages": history + [{"role": "user", "content": prompt}],
            "stream": False,
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.settings.ollama_base_url.rstrip('/')}/api/chat", json=payload
            )
            if response.status_code != 200:
                raise LLMProviderError(
                    f"Ollama error ({response.status_code}): {response.text}"
                )
            data = response.json()
        return data.get("message", {}).get("content", "").strip()

    async def _call_gemini(self, prompt: str, history: List[Dict[str, str]]) -> str:
        def _sync_call() -> str:
            import google.generativeai as genai

            if not self.settings.gemini_api_key:
                raise LLMProviderError("Missing GEMINI_API_KEY in environment.")

            genai.configure(api_key=self.settings.gemini_api_key)
            model = genai.GenerativeModel(self.settings.gemini_model)

            # Gemini expects text parts, we flatten the history
            formatted_history = "\n".join(
                f"{msg['role'].capitalize()}: {msg['content']}" for msg in history
            )
            full_prompt = f"{formatted_history}\nUser: {prompt}".strip()
            result = model.generate_content(full_prompt)
            if not result or not result.candidates:
                raise LLMProviderError("Gemini did not return any candidates.")
            return result.candidates[0].content.parts[0].text.strip()

        return await asyncio.to_thread(_sync_call)

