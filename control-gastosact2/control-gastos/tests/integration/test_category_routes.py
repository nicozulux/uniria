"""Rutas de categorías: cada petición se verifica contra el estado de la BD."""
import pytest

from tests.helpers import flashes


def names(seed):
    return [r["name"] for r in seed.query("SELECT name FROM categories ORDER BY id")]


class TestCreate:
    def test_creates_and_persists(self, web, seed):
        response = web.post("/categorias/", name="Comida")
        assert response.status_code == 200
        assert names(seed) == ["Comida"]
        assert flashes(response.text) == [("ok", "Categoría «Comida» creada.")]

    def test_extra_whitespace_is_collapsed(self, web, seed):
        web.post("/categorias/", name="   Salud    y   bienestar  ")
        assert names(seed) == ["Salud y bienestar"]

    @pytest.mark.parametrize("name", ["", "   ", "\t\n"])
    def test_blank_name_is_rejected(self, web, seed, name):
        response = web.post("/categorias/", name=name)
        assert names(seed) == []
        assert flashes(response.text)[0][0] == "error"

    def test_name_length_limit(self, web, seed):
        web.post("/categorias/", name="a" * 50)  # justo en el límite
        web.post("/categorias/", name="b" * 51)  # uno de más
        assert names(seed) == ["a" * 50]

    @pytest.mark.parametrize("duplicate", ["Comida", "comida", "COMIDA", "  comida  "])
    def test_duplicate_is_rejected_ignoring_case_and_spaces(self, web, seed, duplicate):
        web.post("/categorias/", name="Comida")
        response = web.post("/categorias/", name=duplicate)
        assert names(seed) == ["Comida"]
        assert "ya existe" in flashes(response.text)[0][1]

    def test_accents_and_symbols_are_accepted(self, web, seed):
        web.post("/categorias/", name="Educación & Ñandú")
        assert names(seed) == ["Educación & Ñandú"]


class TestList:
    def test_empty_state(self, web):
        assert "Todavía no hay categorías" in web.get("/categorias/").text

    def test_sorted_by_name_with_expense_count(self, web, seed):
        comida, aseo = seed.category("Comida"), seed.category("Aseo")
        seed.expense(100, comida)
        seed.expense(100, comida)
        html = web.get("/categorias/").text
        assert html.index('value="Aseo"') < html.index('value="Comida"')  # orden alfabético
        # El contador de gastos por categoría aparece en la tabla.
        assert '<td class="num">2</td>' in html
        assert '<td class="num">0</td>' in html


class TestRename:
    def test_rename(self, web, seed):
        cat = seed.category("Comida")
        web.post(f"/categorias/{cat}/editar", name="  Alimentos ")
        assert names(seed) == ["Alimentos"]

    def test_rename_keeps_expenses_attached(self, web, seed):
        cat = seed.category("Comida")
        seed.expense(500, cat)
        web.post(f"/categorias/{cat}/editar", name="Alimentos")
        assert seed.scalar("SELECT COUNT(*) FROM expenses WHERE category_id = ?", (cat,)) == 1

    def test_rename_to_own_name_with_other_case_is_allowed(self, web, seed):
        cat = seed.category("comida")
        web.post(f"/categorias/{cat}/editar", name="Comida")
        assert names(seed) == ["Comida"]

    def test_rename_to_existing_name_is_rejected(self, web, seed):
        seed.category("Aseo")
        cat = seed.category("Comida")
        response = web.post(f"/categorias/{cat}/editar", name="aseo")
        assert names(seed) == ["Aseo", "Comida"]
        assert "Ya existe" in flashes(response.text)[0][1]

    def test_rename_to_blank_is_rejected(self, web, seed):
        cat = seed.category("Comida")
        web.post(f"/categorias/{cat}/editar", name="   ")
        assert names(seed) == ["Comida"]

    def test_rename_missing_category_is_404(self, web):
        assert web.post("/categorias/999/editar", name="X").status_code == 404


class TestDelete:
    def test_delete_empty_category(self, web, seed):
        cat = seed.category("Aseo")
        response = web.post(f"/categorias/{cat}/borrar")
        assert names(seed) == []
        assert "borrada" in flashes(response.text)[0][1]

    def test_category_with_expenses_is_protected(self, web, seed):
        cat = seed.category("Comida")
        seed.expense(500, cat)
        response = web.post(f"/categorias/{cat}/borrar")
        assert names(seed) == ["Comida"]
        assert seed.total_cents() == 500  # el gasto sigue ahí
        assert "No se puede borrar" in flashes(response.text)[0][1]

    def test_becomes_deletable_after_its_expenses_are_removed(self, web, seed):
        cat = seed.category("Comida")
        exp = seed.expense(500, cat)
        web.post(f"/gastos/{exp}/borrar")
        web.post(f"/categorias/{cat}/borrar")
        assert names(seed) == []

    def test_only_the_targeted_category_is_deleted(self, web, seed):
        a, b = seed.category("A"), seed.category("B")
        web.post(f"/categorias/{a}/borrar")
        assert names(seed) == ["B"]

    def test_delete_missing_category_is_404(self, web):
        assert web.post("/categorias/999/borrar").status_code == 404
