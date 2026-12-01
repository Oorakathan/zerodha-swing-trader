from __future__ import annotations

import logging
import time

from google import genai
from google.genai import types

from src.llm.base import SYSTEM_PROMPT, BaseLLMProvider, LLMRiskAssessment

logger = logging.getLogger(__name__)


class GeminiProvider(BaseLLMProvider):
    def __init__(
        self,
        api_key: str,
        primary_model: str,
        fallback_model: str,
        max_retries: int = 2,
    ) -> None:
        if not api_key:
            raise ValueError("GEMINI_API_KEY is missing in .env")
        self.client = genai.Client(api_key=api_key)
        self.primary_model = primary_model
        self.fallback_model = fallback_model
        self.max_retries = max_retries

    def _call_model(self, model_name: str, prompt: str) -> LLMRiskAssessment:
        response = self.client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=LLMRiskAssessment,
                temperature=0.1,
            ),
        )
        if not response.text:
            raise RuntimeError(f"Empty response from Gemini model {model_name}")
        return LLMRiskAssessment.model_validate_json(response.text)

    def analyze_risk(self, prompt: str) -> LLMRiskAssessment:
        models_to_try = [self.primary_model]
        if self.fallback_model and self.fallback_model != self.primary_model:
            models_to_try.append(self.fallback_model)

        last_err: Exception | None = None
        for model_name in models_to_try:
            for attempt in range(1, self.max_retries + 1):
                try:
                    return self._call_model(model_name, prompt)
                except Exception as exc:
                    last_err = exc
                    logger.warning(
                        "Gemini model %s failed (attempt %d/%d): %s",
                        model_name,
                        attempt,
                        self.max_retries,
                        exc,
                    )
                    if attempt < self.max_retries:
                        time.sleep(1.5 * attempt)
            logger.warning("Switching from %s to fallback model...", model_name)

        raise RuntimeError(f"All Gemini models failed: {last_err}")