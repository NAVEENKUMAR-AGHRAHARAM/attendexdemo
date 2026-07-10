"""
Ollama/Mistral client with deterministic fallback text.
"""
from __future__ import annotations

import os

import httpx
import structlog

logger = structlog.get_logger()


class LLMClient:
    def __init__(self) -> None:
        self.base_url = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
        self.model = os.getenv("OLLAMA_MODEL", "mistral:7b")
        self.timeout = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "15"))

    async def generate(self, prompt: str, fallback: str) -> str:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={"model": self.model, "prompt": prompt, "stream": False},
                )
                response.raise_for_status()
                text = response.json().get("response", "").strip()
                if text:
                    return text
        except Exception as exc:
            logger.warning("Ollama generation failed; using fallback", error=str(exc))
        return fallback

