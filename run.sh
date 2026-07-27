#!/usr/bin/env bash
# =============================================================================
# run.sh — управление проектом «ООО ПКО Филберт»
#
# Использование:
#   ./run.sh <команда> [аргументы]
#
# Команды:
#   init        Создать .venv и установить все зависимости + браузер Playwright
#   run         Запустить основной сценарий (main.py)
#   test        Прогнать все тесты (unit + E2E)
#   test-unit   Только юнит-тесты (без браузера)
#   test-e2e    Только E2E-тесты (требуется браузер)
#   clean       Удалить output/ (PDF, XLSX, логи)
#   lint        Проверить синтаксис всех .py файлов
#   help        Показать эту справку
# =============================================================================

set -euo pipefail
cd "$(dirname "$0")"

# Пути внутри виртуального окружения
VENV_DIR=".venv"
PYTHON="$VENV_DIR/bin/python"
PIP="$VENV_DIR/bin/pip"

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[0;33m'
NC='\033[0m'

info()  { echo -e "${CYAN}==>${NC} $*"; }
ok()    { echo -e "${GREEN}  ✓${NC} $*"; }
err()   { echo -e "${RED}  ✗${NC} $*" >&2; }
warn()  { echo -e "${YELLOW}  ⚠${NC} $*" >&2; }

# ---------------------------------------------------------------------------
# find_python — найти интерпретатор: .venv если есть, иначе системный
# ---------------------------------------------------------------------------
find_python() {
    # .venv должен быть полноценным: python + pip
    if [ -f "$PYTHON" ] && [ -f "$PIP" ]; then
        echo "$PYTHON"
    elif command -v python3 &>/dev/null; then
        warn ".venv не найден или повреждён, использую системный python3. Запустите './run.sh init'"
        echo "python3"
    else
        err "python3 не найден. Установите Python 3.10+ и запустите './run.sh init'"
        exit 1
    fi
}

# ---------------------------------------------------------------------------
cmd_init() {
    # Удалить старый .venv если есть
    if [ -d "$VENV_DIR" ]; then
        info "Удаление старого .venv..."
        rm -rf "$VENV_DIR"
        ok "Старый .venv удалён"
    fi

    # Создать новый .venv (с фолбэком на --without-pip если нет ensurepip)
    info "Создание виртуального окружения (.venv)..."
    if python3 -m venv "$VENV_DIR" 2>/dev/null; then
        ok "Виртуальное окружение создано (со встроенным pip)"
    else
        warn "ensurepip недоступен (установите python3-venv), создаю .venv без pip..."
        python3 -m venv --without-pip "$VENV_DIR"
        ok "Виртуальное окружение создано (без pip)"

        info "Установка pip в .venv через bootstrap..."
        "$PYTHON" -c "import urllib.request; urllib.request.urlretrieve('https://bootstrap.pypa.io/get-pip.py', '/tmp/get-pip.py')"
        "$PYTHON" /tmp/get-pip.py --quiet
        rm -f /tmp/get-pip.py
        ok "pip установлен"
    fi

    # Обновить pip внутри venv
    info "Обновление pip..."
    "$PIP" install --upgrade pip --quiet
    ok "pip обновлён"

    # Установить зависимости из requirements.txt
    info "Установка зависимостей из requirements.txt..."
    "$PIP" install -r requirements.txt
    ok "Зависимости установлены"

    # Установить Chromium для Playwright
    info "Установка Chromium для Playwright..."
    "$VENV_DIR/bin/playwright" install chromium
    ok "Chromium установлен"

    echo ""
    info "Инициализация завершена. Используйте './run.sh run' для запуска."
}
# run — запустить основной сценарий
# ---------------------------------------------------------------------------
cmd_run() {
    local python
    python="$(find_python)"
    info "Запуск основного сценария..."
    "$python" main.py
    ok "Сценарий завершён. Результаты в output/"
}

# ---------------------------------------------------------------------------
# test — прогнать все тесты
# ---------------------------------------------------------------------------
cmd_test() {
    local python
    python="$(find_python)"
    info "Запуск всех тестов (unit + E2E)..."
    "$python" -m pytest tests/ -v "$@"
    ok "Все тесты пройдены"
}

# ---------------------------------------------------------------------------
# test-unit — только юнит-тесты (без браузера, быстро)
# ---------------------------------------------------------------------------
cmd_test_unit() {
    local python
    python="$(find_python)"
    info "Запуск юнит-тестов (без браузера)..."
    "$python" -m pytest tests/test_utils.py tests/test_models.py tests/test_xlsx_writer.py -v "$@"
    ok "Юнит-тесты пройдены"
}

# ---------------------------------------------------------------------------
# test-e2e — только E2E-тесты (нужен Chromium)
# ---------------------------------------------------------------------------
cmd_test_e2e() {
    local python
    python="$(find_python)"
    info "Запуск E2E-тестов (с браузером)..."
    "$python" -m pytest tests/test_e2e.py -v "$@"
    ok "E2E-тесты пройдены"
}

# ---------------------------------------------------------------------------
# clean — удалить сгенерированные файлы
# ---------------------------------------------------------------------------
cmd_clean() {
    info "Очистка output/ и .pytest_cache/..."
    rm -rf output/ .pytest_cache/
    ok "Очищено"
}

# ---------------------------------------------------------------------------
# lint — проверка синтаксиса Python-файлов
# ---------------------------------------------------------------------------
cmd_lint() {
    local python
    python="$(find_python)"
    info "Проверка синтаксиса..."
    local files=(
        main.py browser.py models.py xlsx_writer.py logger.py
        tests/test_utils.py tests/test_models.py tests/test_xlsx_writer.py tests/test_e2e.py
    )
    for f in "${files[@]}"; do
        "$python" -c "import ast; ast.parse(open('$f').read())" && ok "$f" || err "$f"
    done
}

# ---------------------------------------------------------------------------
# help — справка
# ---------------------------------------------------------------------------
cmd_help() {
    sed -n '/^# =/,/^# =/p' "$0" | grep -v '^#!/' | sed 's/^# //; s/^#$//'
}

# ---------------------------------------------------------------------------
# Диспетчер команд
# ---------------------------------------------------------------------------
case "${1:-help}" in
    init)      shift; cmd_init "$@"      ;;
    run)       shift; cmd_run "$@"       ;;
    test)      shift; cmd_test "$@"      ;;
    test-unit) shift; cmd_test_unit "$@" ;;
    test-e2e)  shift; cmd_test_e2e "$@"  ;;
    clean)     shift; cmd_clean "$@"     ;;
    lint)      shift; cmd_lint "$@"      ;;
    help|--help|-h)
               cmd_help                 ;;
    *)
               echo "Неизвестная команда: ${1:-}"
               echo "Используйте: ./run.sh help"
               exit 1
               ;;
esac
