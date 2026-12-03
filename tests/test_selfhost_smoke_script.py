"""Гайд self-host проверяется скриптом, а не «у меня уже собрано».

03.12.2026: проверка запуска делалась при готовом образе. `scripts/selfhost_smoke.sh` собирает образ заново,
поднимает на свободном порту, ждёт healthy, требует 200 и гасит контейнер. Тест держит состав шагов — чтобы
из скрипта не выпала сборка или проверка кода.
"""
from __future__ import annotations

from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "selfhost_smoke.sh"
SRC = SCRIPT.read_text(encoding="utf-8")


def test_script_builds_before_running():
    build = SRC.index("docker compose build")
    up = SRC.index("docker compose up -d")
    assert build < up, "сборка должна идти до запуска"


def test_script_uses_a_free_port_not_the_live_one():
    assert "DRIFT_PORT" in SRC and "28096" in SRC, "нельзя поднимать на боевом 8095"


def test_script_requires_200_and_cleans_up():
    assert '= "200"' in SRC, "нет требования кода 200"
    assert "docker compose down" in SRC, "контейнер должен останавливаться после проверки"


def test_readme_points_at_the_smoke_script():
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    assert "selfhost_smoke.sh" in readme, "гайд должен ссылаться на проверку, иначе её не найдут"
