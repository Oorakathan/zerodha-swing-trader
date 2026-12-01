# src/llm/factory.py
from __future__ import annotations

from src.config_loader import EnvSecrets, LLMConfig
from src.llm.base import BaseLLMProvider
from src.llm.gemini_provider import GeminiProvider
from src.llm.ollama_provider import OllamaProvider


def create_llm_provider(cfg: LLMConfig, secrets: EnvSecrets) -> BaseLLMProvider:
    if cfg.provider == "gemini":
        return GeminiProvider(
            api_key=secrets.gemini_api_key,
            primary_model=cfg.primary_model,
            fallback_model=cfg.fallback_model,
            max_retries=cfg.max_retries,
        )
    if cfg.provider == "ollama":
        return OllamaProvider(
            base_url=cfg.ollama_base_url,
            model=cfg.ollama_model,
            timeout_seconds=cfg.timeout_seconds,
        )
    raise ValueError(f"Unsupported LLM provider in config.yaml: {cfg.provider}")