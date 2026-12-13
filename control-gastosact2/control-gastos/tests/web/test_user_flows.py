"""Flujos de usuario completos. Aquí NO se toca la BD: solo se navega y se lee la página,
como lo haría una persona en el navegador."""
from tests.helpers import flashes, parse_index


def index(web, url="/"):
    return parse_index(web.get(url).text)


class TestFirstRun:
    def test_pages_load(self, web):
        for url in ("/", "/categorias/"):
            assert web.get(url).status_code == 200

    def test_navigation_links_are_present(self, web):
        html = web.get("/").text
        assert 'href="/"' in html
        assert 'href="/categorias/"' in html

    def test_without_categories_the_form_asks_to_create_one(self, web):
        html = web.get("/").text
        assert "Primero" in html and "crea una categoría" in html
        assert 'name="amount"' not in html  # no se muestra el formulario de gasto

    def test_empty_states(self, web):
        html = web.get("/").text
        assert "No hay gastos para mostrar" in html
        assert index(web).grand_total == "$ 0"

    def test_unknown_page_is_404(self, web):
        assert web.get("/no-existe").status_code == 404

    def test_favicon_does_not_404(self, web):
        response = web.get("/favicon.ico")
        response.close()  # libera el archivo SVG que la respuesta mantiene abierto
        assert response.status_code == 200


def test_complete_user_journey(web):
    """Del primer arranque a un mes de gastos, borrado y limpieza final."""
    # 1. Crear categorías.
    web.post("/categorias/", name="Comida")
    web.post("/categorias/", name="Transporte")
    assert 'name="amount"' in web.get("/").text  # ahora sí aparece el formulario

    # 2. Registrar gastos en dos meses.
    web.post("/gastos", amount="25.000", category_id=1, note="Almuerzo", spent_on="2026-11-10")
    web.post("/gastos", amount="3.200,50", category_id=2, note="Bus", spent_on="2026-12-02")
    web.post("/gastos", amount="10.000", category_id=1, note="Mercado", spent_on="2026-12-05")

    # 3. Totales de toda la historia.
    page = index(web)
    assert page.grand_total == "$ 38.200,50"
    assert page.by_category == {"Comida": "$ 35.000", "Transporte": "$ 3.200,50"}
    assert page.notes == ["Mercado", "Bus", "Almuerzo"]

    # 4. Filtrar por categoría.
    assert index(web, "/?category_id=1").notes == ["Mercado", "Almuerzo"]

    # 5. Filtrar por mes: los totales se recalculan.
    december = index(web, "/?month=2026-12")
    assert december.grand_total == "$ 13.200,50"
    assert december.notes == ["Mercado", "Bus"]

    # 6. Mes + categoría.
    combo = index(web, "/?month=2026-12&category_id=1")
    assert combo.notes == ["Mercado"]
    assert combo.shown_total == "$ 10.000"

    # 7. Borrar un gasto: desaparece y los totales bajan.
    mercado = combo.expenses[0].id
    response = web.post(f"/gastos/{mercado}/borrar", filter_id="1", filter_month="2026-12")
    assert flashes(response.text) == [("ok", "Gasto borrado.")]
    assert index(web).grand_total == "$ 28.200,50"

    # 8. Transporte tiene gastos: no se puede borrar; Comida aún tiene uno, tampoco.
    assert "No se puede borrar" in flashes(web.post("/categorias/2/borrar").text)[0][1]

    # 9. Vaciar y borrar una categoría.
    for row in index(web, "/?category_id=2").expenses:
        web.post(f"/gastos/{row.id}/borrar")
    assert "borrada" in flashes(web.post("/categorias/2/borrar").text)[0][1]
    assert "Transporte" not in index(web).by_category


class TestErrorsAreShownToTheUser:
    def test_invalid_amount_shows_error_and_keeps_totals(self, web):
        web.post("/categorias/", name="Comida")
        web.post("/gastos", amount="1.000", category_id=1)
        response = web.post("/gastos", amount="1,000", category_id=1)
        assert response.status_code == 400
        assert flashes(response.text)[0][0] == "error"
        assert index(web).grand_total == "$ 1.000"

    def test_flash_message_disappears_after_being_shown(self, web):
        first = web.post("/categorias/", name="Comida")
        assert flashes(first.text)
        assert flashes(web.get("/categorias/").text) == []


class TestFilterControls:
    def test_selected_filters_are_preselected_in_the_form(self, web):
        web.post("/categorias/", name="Comida")
        web.post("/gastos", amount="100", category_id=1, spent_on="2026-12-01")
        html = web.get("/?category_id=1&month=2026-12").text
        assert '<option value="1" selected>Comida</option>' in html
        assert '<option value="2026-12" selected>diciembre 2026</option>' in html

    def test_clear_filters_link_only_appears_when_filtering(self, web):
        web.post("/categorias/", name="Comida")
        assert "Quitar filtros" not in web.get("/").text
        assert "Quitar filtros" in web.get("/?category_id=1").text

    def test_category_links_keep_the_selected_month(self, web):
        web.post("/categorias/", name="Comida")
        web.post("/gastos", amount="100", category_id=1, spent_on="2026-12-01")
        html = web.get("/?month=2026-12").text
        assert "category_id=1&amp;month=2026-12" in html

    def test_titles_show_the_selected_month(self, web):
        web.post("/categorias/", name="Comida")
        html = web.get("/?month=2026-12").text
        assert "Total acumulado · diciembre 2026" in html
        assert "Acumulado por categoría · diciembre 2026" in html


class TestCategoryPage:
    def test_rename_and_delete_buttons(self, web):
        web.post("/categorias/", name="Comida")
        web.post("/gastos", amount="100", category_id=1)
        web.post("/categorias/", name="Aseo")
        html = web.get("/categorias/").text
        assert html.count("Renombrar") == 2
        # Solo la categoría con gastos tiene el botón de borrar desactivado.
        assert html.count('class="danger" disabled') == 1

    def test_rename_is_reflected_in_the_expense_list(self, web):
        web.post("/categorias/", name="Comida")
        web.post("/gastos", amount="100", category_id=1, note="pan")
        web.post("/categorias/1/editar", name="Alimentos")
        assert index(web).expenses[0].category == "Alimentos"
