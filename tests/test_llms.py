"""llms.txt для AI-агентов: тарифы и адрес из DRIFT_BASE_URL.

26.12.2026: цены в /llms.txt уже расходились с кодом — тест держит 100 checks/day,
0.005 USDC/call, 99 USDC/30 дней и подстановку публичного URL при override.
"""
from __future__ import annotations

import http_server


def test_llms_prices_match_tariffs():
    text = http_server._llms()
    assert "100 checks/day" in text
    assert "0.005 USDC" in text
    assert "99 USDC" in text and "30-day" in text


def test_llms_uses_base_url_override(monkeypatch):
    monkeypatch.setenv("DRIFT_BASE_URL", "https://example.test/")
    text = http_server._llms()
    assert "Canonical: https://example.test/\n" in text
    assert "MCP endpoint: https://example.test/mcp" in text
    assert "https://drift.rta.lat" not in text
