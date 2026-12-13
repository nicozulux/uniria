"""Fixtures compartidos por toda la suite.

Garantías de aislamiento:
  * Cada prueba usa una base SQLite nueva dentro de ``tmp_path`` (pytest la borra).
  * Un fixture de sesión comprueba, al terminar, que ``instance/gastos.db``
    (la base real) no cambió ni un byte.
"""
import hashlib
import sqlite3
from pathlib import Path

import pytest

from app import create_app
from tests.helpers import csrf_token

REAL_DB = Path(__file__).resolve().parent.parent / "instance" / "gastos.db"


def pytest_collection_modifyitems(items):
    """Etiqueta cada prueba según su carpeta: unit / integration / web."""
    for item in items:
        nodeid = item.nodeid.replace("\\", "/")
        for layer in ("unit", "integration", "web"):
            if nodeid.startswith(f"tests/{layer}/"):
                item.add_marker(getattr(pytest.mark, layer))


def _fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


@pytest.fixture(scope="session", autouse=True)
def real_database_is_untouched():
    before = _fingerprint(REAL_DB)
    yield
    assert _fingerprint(REAL_DB) == before, "¡Las pruebas modificaron la base real!"


@pytest.fixture
def app(tmp_path):
    """Aplicación Flask con su propia base de datos temporal."""
    return create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "clave-de-pruebas",
            "DATABASE": str(tmp_path / "test.db"),
        }
    )


class Web:
    """Cliente HTTP que añade solo el token CSRF a los POST.

    ``post`` sigue las redirecciones (como un navegador) y devuelve la página final.
    """

    def __init__(self, client):
        self.client = client
        self._token = None

    @property
    def token(self):
        if self._token is None:
            self._token = csrf_token(self.client.get("/categorias/").text)
        return self._token

    def get(self, url):
        return self.client.get(url)

    def post(self, url, follow=True, **data):
        data["csrf_token"] = self.token
        return self.client.post(url, data=data, follow_redirects=follow)

    def post_without_token(self, url, **data):
        return self.client.post(url, data=data)


@pytest.fixture
def web(app):
    return Web(app.test_client())


class Seed:
    """Inserta datos directamente en SQLite, sin pasar por las rutas.

    Así las pruebas de integración no dependen de que las rutas de creación
    funcionen para preparar su escenario.
    """

    def __init__(self, path):
        self.path = path

    def _run(self, sql, params=()):
        con = sqlite3.connect(self.path)
        try:
            con.execute("PRAGMA foreign_keys = ON")
            with con:
                return con.execute(sql, params).lastrowid
        finally:
            con.close()

    def category(self, name):
        return self._run("INSERT INTO categories (name) VALUES (?)", (name,))

    def expense(self, cents, category_id, note="", spent_on="2026-12-01"):
        return self._run(
            "INSERT INTO expenses (amount_cents, category_id, note, spent_on)"
            " VALUES (?, ?, ?, ?)",
            (cents, category_id, note, spent_on),
        )

    def query(self, sql, params=()):
        """SELECT que devuelve una lista de filas (sqlite3.Row)."""
        con = sqlite3.connect(self.path)
        con.row_factory = sqlite3.Row
        try:
            return con.execute(sql, params).fetchall()
        finally:
            con.close()

    def scalar(self, sql, params=()):
        return self.query(sql, params)[0][0]

    def total_cents(self):
        return self.scalar("SELECT COALESCE(SUM(amount_cents), 0) FROM expenses")


@pytest.fixture
def seed(app):
    # La app ya creó las tablas al arrancar.
    return Seed(app.config["DATABASE"])
