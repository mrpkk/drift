"""Смоук self-host: порт обязан быть свободным, а не «как-нибудь поднимется»."""
import socket
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import smoke_selfhost as sh  # noqa: E402


def test_free_port_is_bindable():
    port = sh.free_port(28095, 5)
    assert 28095 <= port < 28100
    with socket.socket() as s:
        s.bind(("127.0.0.1", port))   # если занят — тест упадёт


def test_free_port_skips_busy_port():
    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen(1)
        taken = busy.getsockname()[1]
        assert sh.free_port(taken, 3) > taken, "занятый порт не пропущен"


def test_smoke_script_mentions_both_promises():
    text = (Path(__file__).resolve().parents[1] / "scripts" / "smoke_selfhost.py").read_text(encoding="utf-8")
    assert "/health" in text and "tools/list" in text, "смоук должен проверять обещания README"


def test_smoke_can_rebuild_before_run():
    """Смоук обязан уметь собрать образ из текущего кода: иначе он проверяет прошлую сборку."""
    src = (Path(__file__).resolve().parents[1] / "scripts" / "smoke_selfhost.py").read_text(encoding="utf-8")
    assert "def build(" in src and '"compose", "build"' in src
    assert "--build" in src


def test_build_failure_is_reported_not_swallowed(monkeypatch):
    import sys as _sys

    class Proc:
        returncode = 1
        stdout = ""
        stderr = "failed to solve"

    sh.ROOT = Path("/tmp")
    monkeypatch.setattr(sh.subprocess, "run", lambda *a, **k: Proc())
    problems = sh.build(timeout=5)
    assert problems and "build" in problems[0]
