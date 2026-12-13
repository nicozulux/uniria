@echo off
rem Prepara el entorno de pruebas (Windows CMD y PowerShell) y ejecuta la suite.
rem   setup_tests.bat                 -> pruebas con detalle y cobertura
rem   setup_tests.bat -m unit         -> cualquier argumento se pasa a pytest
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (set "PYTHON=py") else (set "PYTHON=python")

echo [1/3] Creando el entorno virtual (.venv)...
if not exist ".venv\Scripts\python.exe" (
    %PYTHON% -m venv .venv
    if errorlevel 1 goto error
)

echo [2/3] Instalando dependencias (Flask, pytest, pytest-cov)...
".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto error

echo [3/3] Ejecutando las pruebas...
set "ARGS=%*"
if "%~1"=="" set "ARGS=-v --cov=app --cov-report=term-missing"
".venv\Scripts\python.exe" -m pytest %ARGS%
exit /b %errorlevel%

:error
echo.
echo ERROR: no se pudo preparar el entorno. Comprueba que Python 3.10 o superior esta instalado.
exit /b 1
