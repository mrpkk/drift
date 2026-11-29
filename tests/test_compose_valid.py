"""compose-файл должен быть валиден по схеме, а не «похож на YAML».

29.11.2026: тесты читали YAML как словарь и проверяли поля, но никто не запускал
`docker compose config`. Опечатка в ключе (`healthchek`, `read_ony`) проходила все тесты
и ломала запуск у клиента — а это первый шаг self-host.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


pytestmark = pytest.mark.skipif(shutil.which("docker") is None, reason="docker не установлен")


def test_compose_config_accepts_the_file():
    res = subprocess.run(["docker", "compose", "config", "-q"], cwd=ROOT,
                         capture_output=True, text=True, timeout=120)
    assert res.returncode == 0, res.stderr[-400:]


def test_rendered_config_keeps_hardening():
    """Схема применяет дефолты — после рендера инварианты должны остаться."""
    out = subprocess.run(["docker", "compose", "config"], cwd=ROOT,
                         capture_output=True, text=True, timeout=120).stdout
    assert "read_only: true" in out
    assert "no-new-privileges:true" in out
    assert "127.0.0.1:" in out, "порт наружу не должен открываться по умолчанию"


def test_healthcheck_binary_exists_in_the_image():
    """Healthcheck в compose зовёт python3 — база образа обязана его иметь."""
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "FROM python:3" in dockerfile
    assert "python3" in compose.split("healthcheck", 1)[1].split("volumes", 1)[0]


def test_readme_states_measured_selfhost_facts():
    """Замер запуска — часть гайда: клиент видит, что обещание проверено прогоном."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "Measured 29.11.2026" in readme
    assert "uid 10001" in readme
    assert "Up (healthy)" in readme
