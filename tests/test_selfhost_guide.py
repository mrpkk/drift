"""Гайд self-host: инструкция и compose обязаны совпадать.

03.12.2026: проверено живьём — `DRIFT_PORT=28095 docker compose up -d` → контейнер `Up (healthy)`,
`/health` на альтернативном порту отдаёт 200. Тест держит три вещи, которые легко потерять при правке
compose или README: привязку к 127.0.0.1, безопасность контейнера и наличие самих команд в гайде.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")


def test_port_is_bound_to_localhost_and_overridable():
    assert "127.0.0.1:${DRIFT_PORT:-8095}:8095" in COMPOSE, "порт торчит наружу или не переопределяется"


def test_container_is_hardened():
    """Проверено живьём 03.12.2026: `cap_drop: ALL` и `user: 10001` ломают запуск (exit 1 и 127),
    поэтому держим то, что реально работает: read_only, no-new-privileges, лимиты и healthcheck."""
    assert "read_only: true" in COMPOSE
    assert "no-new-privileges:true" in COMPOSE
    assert "pids_limit:" in COMPOSE and "mem_limit:" in COMPOSE
    assert "healthcheck:" in COMPOSE, "нет healthcheck — «Up» не значит «готов»"


def test_image_is_pinned_not_latest():
    assert "image: drift-mandate:local" in COMPOSE
    assert ":latest" not in COMPOSE


def test_readme_has_copy_paste_quickstart():
    for needle in ("docker compose up -d --build", "docker compose ps", "DRIFT_PORT=28095",
                   "curl -s http://127.0.0.1:8095/health"):
        assert needle in README, f"в гайде нет строки: {needle}"
