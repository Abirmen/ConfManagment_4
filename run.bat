@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"

set "PSHELL=powershell"
where pwsh >nul 2>nul
if %errorlevel%==0 set "PSHELL=pwsh"

echo ================================================
echo   ConfManagment_4 - полный прогон проверок
echo ================================================

echo.
echo [1/5] Модульные тесты Python
%PYTHON% -m unittest discover -s tests -v
if errorlevel 1 goto failed

echo.
echo [2/5] Конструкционные тесты
%PSHELL% -NoProfile -ExecutionPolicy Bypass -File "tests\test_syntax.ps1"
if errorlevel 1 goto failed

echo.
echo [3/5] Тесты диагностики ошибок
%PSHELL% -NoProfile -ExecutionPolicy Bypass -File "tests\test_errors.ps1"
if errorlevel 1 goto failed

echo.
echo [4/5] Предметные примеры
%PSHELL% -NoProfile -ExecutionPolicy Bypass -File "tests\test_examples.ps1"
if errorlevel 1 goto failed

echo.
echo [5/5] Демонстрационный прогон через stdin
type "tests\web_service.cfg" | %PYTHON% src\main.py
if errorlevel 1 goto failed

echo.
echo Все проверки пройдены.
exit /b 0

:failed
echo.
echo Проверки завершились с ошибкой.
exit /b 1
