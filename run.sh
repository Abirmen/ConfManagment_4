#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

detect_python() {
    for candidate in python python3 py; do
        if command -v "$candidate" >/dev/null 2>&1; then
            if "$candidate" -c "import sys" >/dev/null 2>&1; then
                echo "$candidate"
                return 0
            fi
        fi
    done
    return 1
}

PYTHON=$(detect_python) || {
    echo "Python 3 не найден в PATH" >&2
    exit 1
}

run_syntax() {
    for cfg in tests/comments_numbers_strings.cfg \
               tests/arrays_dicts_nested.cfg \
               tests/constants_postfix.cfg; do
        echo "--- $cfg ---"
        "$PYTHON" src/main.py < "$cfg" > /dev/null
        echo "OK: XML построен"
    done
}

run_errors() {
    for cfg in tests/err_*.cfg; do
        echo "--- $cfg ---"
        if "$PYTHON" src/main.py < "$cfg" > /dev/null 2>/dev/null; then
            echo "ОШИБКА: ожидался ненулевой код возврата для $cfg" >&2
            exit 1
        fi
        echo "OK: ошибка обнаружена"
    done
}

run_examples() {
    for cfg in tests/game_config.cfg \
               tests/sensor_network.cfg \
               tests/web_service.cfg; do
        echo "--- $cfg ---"
        "$PYTHON" src/main.py < "$cfg" > /dev/null
        echo "OK: пример транслирован"
    done
}

echo "[1/4] Модульные тесты Python"
"$PYTHON" -m unittest discover -s tests -v

if command -v pwsh >/dev/null 2>&1; then
    echo "[2/4] Конструкционные тесты (PowerShell)"
    pwsh -NoProfile -File tests/test_syntax.ps1
    echo "[3/4] Тесты диагностики (PowerShell)"
    pwsh -NoProfile -File tests/test_errors.ps1
    echo "[4/4] Предметные примеры (PowerShell)"
    pwsh -NoProfile -File tests/test_examples.ps1
else
    echo "[2/4] Конструкционные тесты"
    run_syntax
    echo "[3/4] Тесты диагностики"
    run_errors
    echo "[4/4] Предметные примеры"
    run_examples
fi

echo "Демонстрационный прогон: tests/web_service.cfg"
"$PYTHON" src/main.py < tests/web_service.cfg | head -n 20

echo "Все проверки пройдены."
