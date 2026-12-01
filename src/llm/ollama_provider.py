# src/llm/ollama_provider.py
from __future__ import annotations

import httpx

from src.llm.base import SYSTEM_PROMPT, BaseLLMProvider, LLMRiskAssessment


class OllamaProvider(BaseLLMProvider):
    def __init__(self, base_url: str, model: str, timeout_seconds: int = 30) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds

    def analyze_risk(self, prompt: str) -> LLMRiskAssessment:
        payload = {
            "model": self.model,
            "system": SYSTEM_PROMPT,
            "prompt": prompt,
            "format": LLMRiskAssessment.model_json_schema(),
            "stream": False,
            "options": {"temperature": 0.1},
        }
        resp = httpx.post(
            f"{self.base_url}/api/generate",
            json=payload,
            timeout=float(self.timeout_seconds),
        )
        resp.raise_for_status()
        raw_json = resp.json().get("response", "")
        return LLMRiskAssessment.model_validate_json(raw_json)