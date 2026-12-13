"""Acumulados: el total general y por categoría deben ser EXACTOS al centavo.

Cada prueba verifica dos cosas: lo que dice la BD (centavos) y lo que muestra
la página (texto formateado).
"""
import pytest

from tests.helpers import parse_index


def index(web, url="/"):
    return parse_index(web.get(url).text)


def test_empty_app_shows_zero(web):
    assert index(web).grand_total == "$ 0"


def test_categories_without_expenses_show_zero(web, seed):
    seed.category("Comida")
    seed.category("Aseo")
    assert index(web).by_category == {"Aseo": "$ 0", "Comida": "$ 0"}


def test_general_and_per_category_totals(web, seed):
    comida, bus = seed.category("Comida"), seed.category("Transporte")
    seed.expense(2_500_000, comida)  # 25.000
    seed.expense(1_250_050, comida)  # 12.500,50
    seed.expense(320_000, bus)  # 3.200

    page = index(web)
    assert page.by_category == {"Comida": "$ 37.500,50", "Transporte": "$ 3.200"}
    assert page.grand_total == "$ 40.700,50"
    assert seed.total_cents() == 4_070_050


def test_total_equals_sum_of_categories(web, seed):
    cats = [seed.category(n) for n in "ABC"]
    for i, cat in enumerate(cats, start=1):
        seed.expense(i * 111, cat)
        seed.expense(i * 7, cat)
    expected = sum(i * 118 for i in (1, 2, 3))
    assert seed.total_cents() == expected
    assert index(web).grand_total == f"$ {expected // 100},{expected % 100:02d}"


def test_no_floating_point_drift(web, seed):
    """0,10 + 0,20 en float da 0.30000000000000004; en centavos enteros, exacto."""
    cat = seed.category("Comida")
    seed.expense(10, cat)
    seed.expense(20, cat)
    assert seed.total_cents() == 30
    assert index(web).grand_total == "$ 0,30"


def test_many_small_amounts_add_up_exactly(web, seed):
    cat = seed.category("Comida")
    for _ in range(100):
        seed.expense(10, cat)  # cien veces $0,10
    assert index(web).grand_total == "$ 10"


def test_large_amounts_do_not_overflow(web, seed):
    cat = seed.category("Comida")
    seed.expense(10**14, cat)  # el tope de la app
    seed.expense(10**14, cat)
    assert index(web).grand_total == "$ 2.000.000.000.000"


def test_totals_updated_after_creating_through_the_form(web):
    web.post("/categorias/", name="Comida")
    web.post("/gastos", amount="0,10", category_id="1")
    web.post("/gastos", amount="0,20", category_id="1")
    assert index(web).grand_total == "$ 0,30"


def test_totals_updated_after_delete(web, seed):
    cat = seed.category("Comida")
    seed.expense(1_000, cat)
    gone = seed.expense(2_000, cat)
    web.post(f"/gastos/{gone}/borrar")
    page = index(web)
    assert page.grand_total == "$ 10"
    assert page.by_category == {"Comida": "$ 10"}


def test_category_filter_changes_shown_total_but_not_overall(web, seed):
    comida, bus = seed.category("Comida"), seed.category("Transporte")
    seed.expense(10_000, comida)
    seed.expense(5_000, bus)
    page = index(web, f"/?category_id={bus}")
    assert page.shown_total == "$ 50"
    assert page.grand_total == "$ 150"  # el total general no depende del filtro de categoría
    assert page.by_category == {"Comida": "$ 100", "Transporte": "$ 50"}


def test_ordering_of_category_totals_is_descending(web, seed):
    small, big = seed.category("Pequeña"), seed.category("Grande")
    seed.expense(100, small)
    seed.expense(900, big)
    assert list(index(web).by_category) == ["Grande", "Pequeña"]


class TestMonthlyTotals:
    @pytest.fixture
    def data(self, seed):
        comida, bus = seed.category("Comida"), seed.category("Transporte")
        seed.expense(10_000, comida, spent_on="2026-11-15")
        seed.expense(2_000, bus, spent_on="2026-11-30")
        seed.expense(30_000, comida, spent_on="2026-12-01")
        seed.expense(4_000, bus, spent_on="2026-12-31")
        self.comida, self.bus = comida, bus

    def test_no_month_is_whole_history(self, web, data):
        assert index(web).grand_total == "$ 460"

    def test_month_recomputes_general_and_per_category(self, web, data):
        page = index(web, "/?month=2026-11")
        assert page.grand_total == "$ 120"
        assert page.by_category == {"Comida": "$ 100", "Transporte": "$ 20"}

    def test_month_with_category_keeps_month_general_total(self, web, data):
        page = index(web, f"/?month=2026-12&category_id={self.bus}")
        assert page.grand_total == "$ 340"  # total del mes completo
        assert page.shown_total == "$ 40"  # solo la intersección

    def test_month_without_expenses_totals_zero(self, web, data):
        page = index(web, "/?month=2020-01")
        assert page.grand_total == "$ 0"
        assert page.by_category == {"Comida": "$ 0", "Transporte": "$ 0"}
