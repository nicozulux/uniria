#!/usr/bin/env bash
# Prepara el entorno de pruebas (Linux / macOS) y ejecuta la suite.
#   ./setup_tests.sh                 -> pruebas con detalle y cobertura
#   ./setup_tests.sh -m unit         -> cualquier argumento se pasa a pytest
set -euo pipefail
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"

echo "[1/3] Creando el entorno virtual (.venv)..."
[ -x ".venv/bin/python" ] || "$PYTHON" -m venv .venv

echo "[2/3] Instalando dependencias (Flask, pytest, pytest-cov)..."
.venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt

echo "[3/3] Ejecutando las pruebas..."
if [ "$#" -eq 0 ]; then
  set -- -v --cov=app --cov-report=term-missing
fi
exec .venv/bin/python -m pytest "$@"
