#!/usr/bin/env python3
"""Проверка self-host всерьёз: поднять контейнер на свободном порту, дождаться healthy,
спросить /health и tools/list, погасить. Один прогон — одно доказательство, что README не врёт.

    python3 scripts/smoke_selfhost.py            # поднять, проверить, погасить
    python3 scripts/smoke_selfhost.py --keep     # оставить контейнер (для ручной отладки)

Порт по умолчанию 28095: 8095 занимает системный drift, 18095 — чужой http.server (28.11.2026).
"""
from __future__ import annotations

import argparse
import json
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

DEFAULT_PORT = 28095
ROOT = None  # задаётся в main: каталог репозитория


def free_port(start: int = DEFAULT_PORT, tries: int = 20) -> int:
    """Первый свободный порт из диапазона — чтобы не наступить на чужой сервис."""
    for port in range(start, start + tries):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise SystemExit(f"нет свободного порта в {start}..{start + tries - 1}")


def http_json(url: str, payload: dict | None = None, timeout: int = 15) -> tuple[int, dict]:
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, method="GET" if payload is None else "POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {}


def build(timeout: int = 900) -> list[str]:
    """Собрать образ из текущего кода: иначе «проверка запуска» проверяет старый образ.

    29.11.2026: смоук поднимал уже собранный образ, то есть мог подтверждать прошлую сборку.
    """
    proc = subprocess.run(["docker", "compose", "build"], cwd=ROOT, capture_output=True,
                          text=True, timeout=timeout)
    tail = (proc.stdout + proc.stderr).strip().splitlines()[-3:]
    return [] if proc.returncode == 0 else [f"docker compose build: {' | '.join(tail)[:200]}"]


def run(port: int, wait_s: int = 90, do_build: bool = False) -> list[str]:
    """Поднять, дождаться, проверить. Возвращает список проблем (пусто — всё хорошо)."""
    if do_build:
        problems = build()
        if problems:
            return problems
    env = {"DRIFT_PORT": str(port)}
    problems: list[str] = []
    up = subprocess.run(["docker", "compose", "up", "-d"], cwd=ROOT, env={**__import__("os").environ, **env},
                        capture_output=True, text=True, timeout=300)
    if up.returncode != 0:
        return [f"docker compose up: {(up.stderr or up.stdout).strip()[:160]}"]
    deadline = time.time() + wait_s
    status = ""
    while time.time() < deadline:
        ps = subprocess.run(["docker", "compose", "ps", "--format", "{{.Status}}"], cwd=ROOT,
                            capture_output=True, text=True, timeout=60).stdout.strip()
        status = ps
        if "healthy" in ps:
            break
        if "unhealthy" in ps or "Exited" in ps:
            problems.append(f"контейнер не поднялся: {ps[:80]}")
            return problems
        time.sleep(3)
    else:
        problems.append(f"нет healthy за {wait_s} с: {status[:80]}")
        return problems
    code, body = http_json(f"http://127.0.0.1:{port}/health")
    if code != 200 or body.get("status") != "ok":
        problems.append(f"/health: {code} {str(body)[:80]}")
    code, body = http_json(f"http://127.0.0.1:{port}/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    tools = ((body.get("result") or {}).get("tools") or [])
    if code != 200 or not tools:
        problems.append(f"tools/list: {code}, инструментов {len(tools)}")
    return problems


def main() -> int:
    global ROOT
    import os
    from pathlib import Path

    ROOT = Path(__file__).resolve().parents[1]
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=0, help="0 — первый свободный")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--build", action="store_true", help="собрать образ из текущего кода перед запуском")
    a = ap.parse_args()
    port = a.port or free_port()
    problems = run(port, do_build=a.build)
    if not a.keep:
        subprocess.run(["docker", "compose", "down"], cwd=ROOT, capture_output=True, text=True, timeout=180)
    print(f"порт {port} · проблем: {len(problems)}")
    for p in problems:
        print("  -", p)
    if not problems:
        print("ok: контейнер поднялся healthy, /health 200, tools/list отвечает")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
