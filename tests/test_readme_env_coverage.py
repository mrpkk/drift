"""Каждая переменная, которую читает код, названа в README с поведением по умолчанию.

03.12.2026: код читал 10 переменных `DRIFT_*`, в README были описаны 5. Самохостер узнавал про
`DRIFT_STATE_DIR` и `DRIFT_BASE_URL` только из исходников — а `DRIFT_X402_NETWORK` по умолчанию
тестовая сеть, и без этой строки он бы ждал настоящих денег на тестовом контракте.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "\n".join((ROOT / f).read_text(encoding="utf-8") for f in
                   ("http_server.py", "drift.py", "x402_gate.py", "ratelimit.py", "subscription.py"))
README = (ROOT / "README.md").read_text(encoding="utf-8")


def _envs() -> set[str]:
    return set(re.findall(r"(DRIFT_[A-Z0-9_]+)", SOURCE))


def test_every_env_var_the_code_reads_is_documented():
    missing = sorted(e for e in _envs() if e not in README)
    assert not missing, f"в README не описаны: {missing}"


def test_readme_has_a_table_with_defaults():
    block = README.split("## Environment variables", 1)[1].split("\n## ", 1)[0]
    rows = [line for line in block.splitlines() if line.startswith("| `DRIFT_")]
    assert len(rows) >= len(_envs()) - 1, f"строк {len(rows)}, переменных {len(_envs())}"
    for row in rows:
        assert row.count("|") >= 4, f"нет колонки значения по умолчанию: {row}"


def test_mainnet_warning_is_not_hidden():
    """Дефолт — тестовая сеть. Если это не написано, первые деньги уйдут в никуда."""
    block = README.split("## Environment variables", 1)[1].split("\n## ", 1)[0]
    assert "base-sepolia" in block
    assert "eip155:8453" in block
