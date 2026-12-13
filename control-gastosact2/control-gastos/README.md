# Control de gastos personales (MVP)

Aplicación web local hecha con Flask y SQLite, con una suite de pruebas automatizadas en pytest.

## Requisitos
- Python 3.10 o superior

## Ejecutar la aplicación

1. Entra en la carpeta del proyecto: `cd control-gastos`
2. Crea y activa un entorno virtual:

   | Sistema | Crear | Activar |
   |---|---|---|
   | Windows CMD | `py -m venv .venv` | `.venv\Scripts\activate.bat` |
   | Windows PowerShell | `py -m venv .venv` | `.venv\Scripts\Activate.ps1` |
   | Linux / macOS | `python3 -m venv .venv` | `source .venv/bin/activate` |

3. Instala las dependencias: `pip install -r requirements.txt`
4. Arranca: `python run.py`
5. Abre <http://127.0.0.1:5000>

Para detenerla: `Ctrl + C`.

---

## Pruebas automatizadas (pytest)

### Estrategia

| Capa | Carpeta | Qué comprueba | Velocidad |
|---|---|---|---|
| **Unitarias** | `tests/unit/` | Funciones puras: lectura y formato de montos, helpers del filtro de mes. Sin BD ni servidor. | ms |
| **Integración** | `tests/integration/` | Rutas Flask + SQLite real (temporal). Cada petición se verifica contra el estado de la BD. Incluye esquema, categorías, gastos, acumulados y seguridad. | ~2 s |
| **Flujo web** | `tests/web/` | Recorridos completos de usuario leyendo solo el HTML renderizado: crear, registrar, filtrar, borrar. | <1 s |

**Prioridades (de más a menos crítico)**
1. **Dinero exacto:** conversión de montos a centavos, formato local y acumulados al centavo (sin errores de float).
2. **Integridad de datos:** no se guarda nada inválido; no se pierden ni se duplican gastos; una categoría con gastos no se puede borrar.
3. **Filtros y totales:** categoría, mes y su combinación; límites del mes (día 1, 31, 29 de febrero).
4. **Seguridad básica:** CSRF en todas las rutas POST, inyección SQL, escape de HTML (XSS).
5. **Experiencia:** mensajes de error, formulario que conserva lo escrito, estados vacíos, redirecciones que mantienen filtros.

**Casos límite cubiertos:** `0,01` (mínimo), `0`, negativos, `1,000` (ambiguo, se rechaza), `25.00` (decimal, no miles), más de 2 decimales, números enormes, el tope de un billón, fechas inexistentes (`2026-02-29`), año bisiesto, nombres duplicados sin distinguir mayúsculas, texto en el límite exacto (50 y 200 caracteres) y uno de más.

### Aislamiento
- Cada prueba usa una **base SQLite nueva en una carpeta temporal** que pytest borra al terminar.
- Al final de la sesión, un fixture comprueba que `instance/gastos.db` (tu base real) **no cambió**.
- Las pruebas no necesitan servidor, internet ni datos previos, y pasan en cualquier orden.

### Ejecutar las pruebas

**Opción rápida: un solo comando.** El script crea el entorno virtual, instala las dependencias de `requirements.txt` (Flask, pytest y pytest-cov) y ejecuta toda la suite con detalle y cobertura.

| Sistema | Comando (desde la carpeta del proyecto) |
|---|---|
| Windows CMD | `setup_tests.bat` |
| Windows PowerShell | `.\setup_tests.bat` |
| Linux / macOS | `./setup_tests.sh` |

Cualquier argumento se pasa a pytest, por ejemplo `setup_tests.bat -m unit`.

**Opción manual** (con el entorno virtual activado, ver arriba):

```
pip install -r requirements.txt
py -m pytest -v --cov=app --cov-report=term-missing
```

En Linux/macOS: `python3 -m pytest -v --cov=app --cov-report=term-missing`. Dentro del entorno virtual activado también sirve `pytest` a secas.

**Variantes útiles** (tras `python -m pytest`):

| Objetivo | Comando |
|---|---|
| Solo una capa | `-m unit`, `-m integration` o `-m web` |
| Un archivo | `tests/unit/test_amount_parsing.py` |
| Pruebas cuyo nombre contenga un texto | `-k "month"` |
| Parar en el primer fallo | `-x` |
| Informe de cobertura en HTML | `--cov=app --cov-report=html` (abre `htmlcov/index.html`) |

Resultado esperado: `213 passed` y cobertura del 100 % de `app/`.

### Estructura de pruebas
```
tests/
├── conftest.py                 # fixtures: app con BD temporal, cliente web, datos semilla
├── helpers.py                  # lee totales, filas y mensajes del HTML
├── unit/
│   ├── test_amount_parsing.py  # texto -> centavos (válidos, inválidos, ambiguos, tope)
│   ├── test_money_formatting.py# centavos -> texto, ida y vuelta
│   └── test_month_helpers.py
├── integration/
│   ├── test_database_schema.py # restricciones de SQLite
│   ├── test_category_routes.py # crear, listar, renombrar, borrar
│   ├── test_expense_routes.py  # registrar, validar, filtrar, borrar
│   ├── test_totals.py          # acumulados exactos general / categoría / mes
│   └── test_security.py        # CSRF, inyección SQL, XSS
└── web/
    └── test_user_flows.py      # recorridos completos y mensajes al usuario
pytest.ini                      # configuración, marcadores, warnings = error
setup_tests.bat / .sh           # script de instalación y ejecución
```

### Cómo añadir una prueba
Pide los fixtures que necesites por nombre:
- `web`: cliente que hace `get(url)` y `post(url, **campos)` (añade el token CSRF solo).
- `seed`: inserta datos directo en la BD (`seed.category("Comida")`, `seed.expense(2_500_000, cat)`) y consulta (`seed.query(...)`, `seed.total_cents()`).
- `app`: la aplicación, por si necesitas configuración propia.

```python
def test_ejemplo(web, seed):
    cat = seed.category("Comida")
    web.post("/gastos", amount="25.000", category_id=cat)
    assert seed.total_cents() == 2_500_000
```

## Estructura del proyecto
```
control-gastos/
├── run.py                  # punto de entrada
├── requirements.txt        # Flask, pytest y pytest-cov
├── setup_tests.bat         # prepara el entorno y ejecuta las pruebas (Windows)
├── setup_tests.sh          # ídem (Linux / macOS)
├── pytest.ini
├── app/
│   ├── __init__.py         # create_app(), configuración, CSRF, favicon
│   ├── db.py               # conexión SQLite
│   ├── schema.sql          # tablas categories y expenses
│   ├── utils.py            # lectura y formato de montos
│   ├── routes/             # categories.py y expenses.py
│   ├── templates/
│   └── static/             # style.css, favicon.svg
├── tests/                  # ver arriba
└── instance/gastos.db      # se crea sola al arrancar
```

## Rutas

| Método | Ruta | Función |
|---|---|---|
| GET | `/` | Totales, formulario y listado |
| GET | `/?category_id=1&month=2026-12` | Filtra por categoría y/o mes (`AAAA-MM`); los totales siguen el mes |
| POST | `/gastos` | Registrar un gasto |
| POST | `/gastos/<id>/borrar` | Borrar un gasto |
| GET | `/categorias/` | Listar categorías |
| POST | `/categorias/` | Crear categoría |
| POST | `/categorias/<id>/editar` | Renombrar categoría |
| POST | `/categorias/<id>/borrar` | Borrar categoría (solo si no tiene gastos) |

## Formato de montos
Punto para miles y coma para decimales: `25.000`, `1.250.000,50`. También se acepta `25000` o `12.50`. Lo ambiguo (`1,000`) se rechaza. En la base se guardan como centavos enteros.

## Problemas comunes
- **`ModuleNotFoundError: No module named 'pytest'`:** falta `pip install -r requirements.txt` o el entorno virtual no está activado. El script `setup_tests` lo evita.
- **`ModuleNotFoundError: No module named 'app'`:** ejecuta pytest desde la carpeta raíz del proyecto (donde está `pytest.ini`).
- **Puerto 5000 ocupado** (frecuente en macOS por AirPlay): `flask --app app run --port 5001`
- **PowerShell no deja activar el entorno:** `Set-ExecutionPolicy -Scope Process RemoteSigned`
- **Empezar de cero:** detén la app y borra `instance/gastos.db`.

## Alcance
MVP para uso local: sin usuarios ni inicio de sesión. No lo publiques en internet tal como está (`run.py` activa el modo debug).
