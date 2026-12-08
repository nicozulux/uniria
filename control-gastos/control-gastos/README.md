# Control de gastos personales (MVP)

Aplicación web local hecha con Flask y SQLite.

## Requisitos
- Python 3.10 o superior

## Cómo ejecutarlo

1. Descomprime el proyecto y entra en la carpeta:
   ```bash
   cd control-gastos
   ```
2. Crea un entorno virtual:
   ```bash
   python3 -m venv .venv        # Windows: py -m venv .venv
   ```
3. Actívalo:
   ```bash
   source .venv/bin/activate    # macOS / Linux
   .venv\Scripts\Activate.ps1   # Windows PowerShell
   .venv\Scripts\activate.bat   # Windows CMD
   ```
4. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
5. Arranca la aplicación:
   ```bash
   python run.py
   ```
6. Abre <http://127.0.0.1:5000>, crea una categoría y registra tu primer gasto.

Para detenerla: `Ctrl + C`.

## Pruebas
```bash
python -m unittest discover -s tests -v
```

## Estructura
```
control-gastos/
├── run.py                 # Punto de entrada
├── requirements.txt
├── README.md
├── app/
│   ├── __init__.py        # create_app(), configuración y CSRF
│   ├── db.py              # Conexión SQLite
│   ├── schema.sql         # Tablas categories y expenses
│   ├── utils.py           # Lectura y formato de montos
│   ├── routes/
│   │   ├── categories.py
│   │   └── expenses.py
│   ├── templates/
│   └── static/style.css
├── tests/test_app.py
└── instance/gastos.db     # Se crea sola al arrancar
```

## Rutas

| Método | Ruta                     | Función                               |
|--------|--------------------------|---------------------------------------|
| GET    | `/`                      | Totales, formulario y listado         |
| GET    | `/?category_id=1`        | Listado filtrado por categoría        |
| POST   | `/gastos`                | Registrar un gasto                    |
| POST   | `/gastos/<id>/borrar`    | Borrar un gasto                       |
| GET    | `/categorias/`           | Listar categorías                     |
| POST   | `/categorias/`           | Crear categoría                       |

## Formato de montos
Punto para miles y coma para decimales: `25.000`, `1.250.000,50`.
También se acepta `25000` o `12.50`. En la base se guardan como centavos (entero).

## Problemas comunes
- **Puerto 5000 ocupado** (frecuente en macOS por AirPlay):
  `flask --app app run --port 5001`
- **PowerShell no deja activar el entorno:**
  `Set-ExecutionPolicy -Scope Process RemoteSigned`
- **Empezar de cero:** detén la app y borra `instance/gastos.db`.

## Alcance
Es un MVP para uso local: no tiene usuarios ni inicio de sesión. No lo publiques
en internet tal como está (`run.py` activa el modo debug).
