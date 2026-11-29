"""`/health` должен говорить, может ли сервис работать, а не только то, что процесс жив.

30.11.2026: ответ был статичным `{"status":"ok"}`. В контейнере с `read_only: true` и томом состояния
это значит: healthcheck зелёный даже когда журнал платежей писать некуда.
"""
from __future__ import annotations

import os
import stat

import pytest

import http_server


def test_without_state_dir_service_is_ready_in_memory(monkeypatch):
    monkeypatch.delenv(http_server.X402_STATE_DIR_ENV, raising=False)
    info = http_server.readiness()
    assert info["ready"] is True and info["state_dir"] is None


def test_writable_state_dir_is_ready(tmp_path, monkeypatch):
    monkeypatch.setenv(http_server.X402_STATE_DIR_ENV, str(tmp_path / "state"))
    info = http_server.readiness()
    assert info["ready"] is True and info["writable"] is True
    assert (tmp_path / "state").exists(), "каталог состояния должен создаваться"


def test_unwritable_state_dir_is_not_ready(tmp_path, monkeypatch):
    blocked = tmp_path / "blocked"
    blocked.mkdir()
    os.chmod(blocked, stat.S_IRUSR | stat.S_IXUSR)  # только чтение
    monkeypatch.setenv(http_server.X402_STATE_DIR_ENV, str(blocked / "state"))
    info = http_server.readiness()
    os.chmod(blocked, 0o700)
    assert info["ready"] is False and info["writable"] is False
    assert info["error"] in ("PermissionError", "OSError")


def test_probe_file_is_removed(tmp_path, monkeypatch):
    monkeypatch.setenv(http_server.X402_STATE_DIR_ENV, str(tmp_path))
    http_server.readiness()
    assert not (tmp_path / ".ready-probe").exists(), "проба не должна оставаться на диске"
