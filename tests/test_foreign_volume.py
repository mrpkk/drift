"""Том, принадлежащий другому пользователю, не должен ломать установку.

30.11.2026: у клиента каталог данных будет создан его uid (1000, 4242 — любым), а не 10001. Проверяем,
что контейнер сам приводит права: PID 1 работает под 10001, `/data/a` принадлежит 10001, `/health` — 200.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(shutil.which("docker") is None, reason="docker не установлен")

IMAGE = "drift-mandate:local"
PORT = 28099


def _health(url: str, tries: int = 20) -> int:
    for _ in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=5) as resp:
                return resp.status
        except Exception:  # noqa: BLE001 — сервис ещё стартует
            time.sleep(2)
    return 0


#: Каталог на настоящем диске: `/tmp` здесь tmpfs, и bind-mount из него даёт в контейнере tmpfs,
#: то есть проверялся бы не том, а память. Права «чужого» каталога выставляем явно.
@pytest.fixture()
def container(tmp_path_factory):
    # берём каталог на диске, а не в /tmp: там tmpfs, и проверялся бы не том, а память
    path = Path("/var/tmp") / f"drift-foreign-{os.getpid()}"
    # каталог мог остаться от прошлого прогона и принадлежать 10001 — убираем через sudo
    subprocess.run(["sudo", "-n", "rm", "-rf", str(path)], capture_output=True)
    path.mkdir(parents=True, exist_ok=True)
    path.chmod(0o700)  # «чужой» режим: у клиента каталог создан его uid без прав для других
    subprocess.run(["docker", "rm", "-f", "drift-foreign-test"], capture_output=True)
    run = subprocess.run(
        ["docker", "run", "-d", "--name", "drift-foreign-test", "-e", "DRIFT_STATE_DIR=/data/a",
         "-v", f"{path}:/data", "-p", f"127.0.0.1:{PORT}:8095", IMAGE],
        capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stderr[-300:]
    yield path
    subprocess.run(["docker", "rm", "-f", "drift-foreign-test"], capture_output=True)


def test_foreign_volume_is_adopted_and_service_is_healthy(container):
    """Проверяем внутри контейнера: снаружи каталог уже принадлежит 10001, и убрать его без root нельзя."""
    assert _health(f"http://127.0.0.1:{PORT}/health") == 200
    out = subprocess.run(["docker", "exec", "drift-foreign-test", "sh", "-c",
                          "stat -c '%u %n' /data /data/a"], capture_output=True, text=True).stdout
    assert "10001 /data" in out, out
    assert "10001 /data/a" in out, out


def test_process_runs_unprivileged(container):
    _health(f"http://127.0.0.1:{PORT}/health")
    out = subprocess.run(["docker", "exec", "drift-foreign-test", "sh", "-c",
                          "grep -E '^Uid' /proc/1/status"], capture_output=True, text=True).stdout
    assert "10001" in out, out
