from __future__ import annotations

from unittest.mock import MagicMock

from src.config_loader import EnvSecrets, LLMConfig
from src.llm.factory import create_llm_provider
from src.llm.gemini_provider import GeminiProvider
from src.llm.ollama_provider import OllamaProvider
from src.news.rss_aggregator import _is_similar


def test_headline_similarity_deduplication() -> None:
    h1 = "Infosys wins $500M European cloud transformation deal"
    h2 = "Infosys wins $500M European cloud deal"
    h3 = "TCS announces Q3 dividend and buyback date"

    assert _is_similar(h1, h2) is True
    assert _is_similar(h1, h3) is False


def test_llm_factory_swaps_provider_via_config() -> None:
    gemini_cfg = LLMConfig(provider="gemini", primary_model="gemini-3.8-flash")
    provider_a = create_llm_provider(gemini_cfg, EnvSecrets(gemini_api_key="dummy-key"))
    assert isinstance(provider_a, GeminiProvider)

    ollama_cfg = LLMConfig(provider="ollama", ollama_model="qwen2.5:3b")
    provider_b = create_llm_provider(ollama_cfg, EnvSecrets())
    assert isinstance(provider_b, OllamaProvider)


def test_gemini_provider_falls_back_on_primary_error() -> None:
    provider = GeminiProvider(
        api_key="dummy-key",
        primary_model="gemini-3.8-flash",
        fallback_model="gemini-3.5-flash-lite",
        max_retries=1,
    )

    valid_json = (
        '{"sentiment_score": -0.7, "risk_level": "HIGH", '
        '"red_flags": ["SEBI notice"], "catalysts": [], '
        '"verified_summary": "Adverse regulatory notice reported."}'
    )

    def fake_generate(model: str, contents: str, config: object) -> MagicMock:
        if model == "gemini-3.8-flash":
            raise RuntimeError("429 RESOURCE_EXHAUSTED")
        mock_resp = MagicMock()
        mock_resp.text = valid_json
        return mock_resp

    provider.client.models.generate_content = fake_generate  # type: ignore[method-assign]
    result = provider.analyze_risk("test prompt")
    assert result.risk_level == "HIGH"
    assert result.sentiment_score == -0.7