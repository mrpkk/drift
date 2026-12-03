#!/usr/bin/env bash
# Проверка гайда self-host от чистого образа: сборка → запуск на свободном порту → /health → остановка.
#
# 03.12.2026: гайд проверялся при уже собранном образе, то есть «работает у того, у кого уже работает».
# Скрипт собирает образ заново, поднимает на 28096 (боевой 8095 занят) и требует 200.
set -eu
PORT="${DRIFT_PORT:-28096}"
cd "$(dirname "$0")/.."

echo "1/4 сборка образа"
docker compose build

echo "2/4 запуск на 127.0.0.1:$PORT"
DRIFT_PORT="$PORT" docker compose up -d

echo "3/4 ожидание healthy (до 60 с)"
for _ in $(seq 1 20); do
  status="$(docker compose ps --format '{{.Status}}' | head -1)"
  case "$status" in *healthy*) break ;; esac
  sleep 3
done
code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/health")"
echo "4/4 /health → $code"
DRIFT_PORT="$PORT" docker compose down >/dev/null
[ "$code" = "200" ] || { echo "self-host не отвечает 200" >&2; exit 1; }
echo "self-host: ok (сборка, запуск, 200, остановка)"
