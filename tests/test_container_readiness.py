"""Readiness работает в образе, а не только на хосте.

30.11.2026: правка `/health` (readiness) была проверена тестами и живым сервисом на хосте, но образ
не пересобирался. В контейнере путь другой (`/data/a` на томе, uid 10001) — обещание «ready false при
недоступном томе» могло не выполниться именно там, где оно нужно.
"""
from __future__ import annotations

import shutil
import subprocess

import pytest


pytestmark = pytest.mark.skipif(shutil.which("docker") is None, reason="docker не установлен")


def test_image_reports_ready_with_writable_state():
    res = subprocess.run(["docker", "run", "--rm", "--network", "none",
                          "-e", "DRIFT_STATE_DIR=/data/a",
                          "--entrypoint", "python3", "drift-mandate:local", "-c",
                          "import sys; sys.path.insert(0,'/app'); import http_server;"
                          "print(http_server.readiness())"],
                         capture_output=True, text=True, timeout=180)
    assert res.returncode == 0, res.stderr[-300:]
    assert "'ready': True" in res.stdout and "'writable': True" in res.stdout


def test_image_reports_not_ready_on_read_only_volume(tmp_path):
    res = subprocess.run(["docker", "run", "--rm", "--network", "none",
                          "-e", "DRIFT_STATE_DIR=/data/a",
                          "-v", f"{tmp_path}:/data:ro",
                          "--entrypoint", "python3", "drift-mandate:local", "-c",
                          "import sys; sys.path.insert(0,'/app'); import http_server;"
                          "print(http_server.readiness())"],
                         capture_output=True, text=True, timeout=180)
    assert res.returncode == 0, res.stderr[-300:]
    assert "'ready': False" in res.stdout and "'writable': False" in res.stdout
