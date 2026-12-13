"""Protecciones básicas: CSRF, inyección SQL y XSS."""
import pytest

from tests.helpers import flashes, parse_index

# Todas las rutas que modifican datos (POST), con una URL válida para cada una.
POST_ROUTES = [
    "/categorias/",
    "/categorias/1/editar",
    "/categorias/1/borrar",
    "/gastos",
    "/gastos/1/borrar",
]


@pytest.mark.parametrize("url", POST_ROUTES)
def test_post_without_token_is_rejected(web, seed, url):
    cat = seed.category("Comida")
    seed.expense(100, cat)
    response = web.post_without_token(url, name="X", amount="1", category_id=str(cat))
    assert response.status_code == 400
    # Nada cambió.
    assert seed.scalar("SELECT COUNT(*) FROM categories") == 1
    assert seed.scalar("SELECT COUNT(*) FROM expenses") == 1


@pytest.mark.parametrize("url", POST_ROUTES)
def test_post_with_wrong_token_is_rejected(web, seed, url):
    seed.category("Comida")
    response = web.post_without_token(url, name="X", csrf_token="falso")
    assert response.status_code == 400


def test_token_from_another_session_is_rejected(app, web):
    """Un token válido en otra sesión (otro navegador) no sirve aquí."""
    other = app.test_client()
    other_token = other.get("/categorias/").text.split('name="csrf_token" value="')[1].split('"')[0]
    web.get("/categorias/")  # esta sesión tiene su propio token
    response = web.post_without_token("/categorias/", name="X", csrf_token=other_token)
    assert response.status_code == 400


def test_get_requests_do_not_need_a_token(web):
    for url in ("/", "/categorias/", "/?month=2026-12"):
        assert web.get(url).status_code == 200


def test_sql_injection_in_text_fields_is_stored_literally(web, seed):
    payload = "x'); DROP TABLE expenses;--"
    web.post("/categorias/", name=payload)
    cat = seed.scalar("SELECT id FROM categories")
    web.post("/gastos", amount="10", category_id=cat, note=payload)
    # Las tablas siguen existiendo y el texto se guardó tal cual.
    assert seed.scalar("SELECT note FROM expenses") == payload


@pytest.mark.parametrize("param", ["category_id", "month"])
def test_sql_injection_in_query_string_is_harmless(web, seed, param):
    cat = seed.category("Comida")
    seed.expense(100, cat)
    response = web.get(f"/?{param}=1 OR 1=1; DROP TABLE expenses")
    assert response.status_code == 200
    assert seed.scalar("SELECT COUNT(*) FROM expenses") == 1


def test_html_in_notes_and_names_is_escaped(web, seed):
    """Jinja escapa por defecto: un <script> guardado se muestra como texto."""
    cat = seed.category("<b>Negrita</b>")
    seed.expense(100, cat, note="<script>alert(1)</script>")
    html = web.get("/").text
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<b>Negrita</b>" not in html
    # Y el parser lo recupera como texto literal.
    assert parse_index(html).expenses[0].note == "<script>alert(1)</script>"


def test_html_in_flash_messages_is_escaped(web):
    response = web.post("/categorias/", name="<img src=x onerror=alert(1)>")
    assert "<img src=x" not in response.text
    assert "<img src=x onerror=alert(1)>" in flashes(response.text)[0][1]
