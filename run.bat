@echo off
REM =============================================================================
REM run.bat — управление проектом «ООО ПКО Филберт» (Windows)
REM
REM Использование:
REM   run.bat <команда> [аргументы]
REM
REM Команды:
REM   init        Создать .venv и установить все зависимости + браузер Playwright
REM   run         Запустить основной сценарий (main.py)
REM   test        Прогнать все тесты (unit + E2E)
REM   test-unit   Только юнит-тесты (без браузера)
REM   test-e2e    Только E2E-тесты (требуется браузер)
REM   clean       Удалить output\ и .pytest_cache\
REM   lint        Проверить синтаксис всех .py файлов
REM   help        Показать эту справку
REM =============================================================================

setlocal enabledelayedexpansion
cd /d "%~dp0"

set VENV_DIR=.venv
set PYTHON=%VENV_DIR%\Scripts\python.exe
set PIP=%VENV_DIR%\Scripts\pip.exe

REM Проверка: использовать .venv если есть, иначе системный python
if exist "%PYTHON%" (
    if exist "%PIP%" (
        set PY=%PYTHON%
        goto :dispatch
    )
)

REM Фолбэк на системный python
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] python не найден. Установите Python 3.10+ и запустите 'run.bat init'
    exit /b 1
)
echo [WARN]  .venv не найден, использую системный python. Запустите 'run.bat init'
set PY=python

:dispatch
if "%1"=="" goto :help
if "%1"=="init"      goto :init
if "%1"=="run"       goto :run
if "%1"=="test"      goto :test
if "%1"=="test-unit" goto :test_unit
if "%1"=="test-e2e"  goto :test_e2e
if "%1"=="clean"     goto :clean
if "%1"=="lint"      goto :lint
if "%1"=="help"      goto :help

echo Неизвестная команда: %1
echo Используйте: run.bat help
exit /b 1

REM ===========================================================================
REM init — создать .venv, установить зависимости и браузер
REM ===========================================================================
:init
    echo ==^> Удаление старого .venv...
    if exist "%VENV_DIR%" rmdir /s /q "%VENV_DIR%"

    echo ==^> Создание виртуального окружения (.venv)...
    python -m venv "%VENV_DIR%"
    if %errorlevel% neq 0 (
        echo [WARN]  Стандартный venv не сработал, пробую --without-pip...
        python -m venv --without-pip "%VENV_DIR%"
        echo ==^> Установка pip через bootstrap...
        %PYTHON% -c "import urllib.request; urllib.request.urlretrieve('https://bootstrap.pypa.io/get-pip.py', 'get-pip.py')"
        %PYTHON% get-pip.py --quiet
        del get-pip.py
    )
    echo   [OK] Виртуальное окружение создано

    echo ==^> Обновление pip...
    %PIP% install --upgrade pip --quiet
    echo   [OK] pip обновлён

    echo ==^> Установка зависимостей из requirements.txt...
    %PIP% install -r requirements.txt
    echo   [OK] Зависимости установлены

    echo ==^> Установка Chromium для Playwright...
    %VENV_DIR%\Scripts\playwright.exe install chromium
    echo   [OK] Chromium установлен

    echo.
    echo ==^> Инициализация завершена. Используйте 'run.bat run' для запуска.
    goto :eof

REM ===========================================================================
REM run — запустить сценарий
REM ===========================================================================
:run
    echo ==^> Запуск основного сценария...
    %PY% main.py
    echo   [OK] Сценарий завершён. Результаты в output\
    goto :eof

REM ===========================================================================
REM test — все тесты
REM ===========================================================================
:test
    echo ==^> Запуск всех тестов (unit + E2E)...
    %PY% -m pytest tests\ -v %2 %3 %4 %5
    echo   [OK] Все тесты пройдены
    goto :eof

REM ===========================================================================
REM test-unit — только юнит-тесты
REM ===========================================================================
:test_unit
    echo ==^> Запуск юнит-тестов (без браузера)...
    %PY% -m pytest tests\test_utils.py tests\test_models.py tests\test_xlsx_writer.py -v %2 %3 %4 %5
    echo   [OK] Юнит-тесты пройдены
    goto :eof

REM ===========================================================================
REM test-e2e — только E2E-тесты
REM ===========================================================================
:test_e2e
    echo ==^> Запуск E2E-тестов (с браузером)...
    %PY% -m pytest tests\test_e2e.py -v %2 %3 %4 %5
    echo   [OK] E2E-тесты пройдены
    goto :eof

REM ===========================================================================
REM clean — очистка
REM ===========================================================================
:clean
    echo ==^> Очистка output\ и .pytest_cache\...
    if exist "output" rmdir /s /q "output"
    if exist ".pytest_cache" rmdir /s /q ".pytest_cache"
    echo   [OK] Очищено
    goto :eof

REM ===========================================================================
REM lint — проверка синтаксиса
REM ===========================================================================
:lint
    echo ==^> Проверка синтаксиса...
    for %%f in (main.py browser.py models.py xlsx_writer.py logger.py config.py cart_manager.py tests\test_utils.py tests\test_models.py tests\test_xlsx_writer.py tests\test_e2e.py) do (
        %PY% -c "import ast; ast.parse(open('%%f').read())" 2>nul && (
            echo   [OK] %%f
        ) || (
            echo   [FAIL] %%f
        )
    )
    goto :eof

REM ===========================================================================
REM help — справка
REM ===========================================================================
:help
    for /f "usebackq delims=" %%l in ("%~f0") do (
        echo %%l | findstr /b "REM" >nul && (
            set "line=%%l"
            echo !line:~4!
        )
    )
    goto :eof
