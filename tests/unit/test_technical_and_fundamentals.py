from __future__ import annotations

import numpy as np
import pandas as pd

from src.config_loader import StrategyConfig
from src.fundamentals.screener_client import parse_screener_html
from src.market.technical_engine import evaluate_technicals


def _make_uptrend_pullback_df() -> pd.DataFrame:
    # 62-day steady uptrend followed by a 7-day pullback into RSI 40-62 and bullish bounce on volume
    dates = pd.date_range("2026-08-01", periods=70, freq="B", tz="Asia/Kolkata")
    closes = (
        np.linspace(100.0, 145.0, 62).tolist()
        + [143.0, 141.0, 139.0, 137.0, 135.5, 134.5, 134.0, 137.5]
    )
    highs = [c + 1.5 for c in closes]
    lows = [c - 1.5 for c in closes]
    opens = [c - 0.5 for c in closes]
    vols = [100_000] * 69 + [180_000]
    return pd.DataFrame(
        {"open": opens, "high": highs, "low": lows, "close": closes, "volume": vols},
        index=dates,
    )


def test_technical_engine_bullish_entry_and_atr_levels() -> None:
    df = _make_uptrend_pullback_df()
    report = evaluate_technicals("INFY", df, None, StrategyConfig(), is_held=False)

    assert report.setup_type == "BULLISH_ENTRY"
    assert report.close_price == 137.5
    assert report.stop_loss is not None and report.stop_loss < report.close_price
    assert report.target_price is not None and report.target_price > report.close_price
    # Verify 1:2 Risk-to-Reward ratio per BR-003
    risk = report.close_price - report.stop_loss
    reward = report.target_price - report.close_price
    assert abs((reward / risk) - 2.0) < 0.05


def test_screener_html_parser_detects_weak_fundamentals() -> None:
    sample_html = """
    <html><body>
      <ul id="top-ratios">
        <li><span class="name">Stock P/E</span><span class="number">28.4</span></li>
        <li><span class="name">ROCE</span><span class="number">11.2</span>%</li>
        <li><span class="name">ROE</span><span class="number">9.5</span>%</li>
        <li><span class="name">Debt to equity</span><span class="number">1.85</span></li>
      </ul>
      <div id="shareholding">
        <table>
          <tr><td>Promoters</td><td>52.0%</td></tr>
          <tr><td>Pledged percentage</td><td>18.5%</td></tr>
        </table>
      </div>
    </body></html>
    """
    report = parse_screener_html("TESTCO", sample_html, sector="Infra")
    assert report.pe_ratio == 28.4
    assert report.debt_to_equity == 1.85
    assert report.promoter_pledge == 18.5
    assert report.health_status == "WEAK"
    assert len(report.red_flags) == 2