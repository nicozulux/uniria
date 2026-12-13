"""Rutas de gastos: registro, validación, filtros y borrado, verificados en la BD."""
import pytest

import app.routes.expenses as expenses_module
from tests.helpers import flashes, parse_index


class FixedDate(expenses_module.date):
    """Fija "hoy" para que la prueba de fecha por defecto sea reproducible."""

    @classmethod
    def today(cls):
        return cls(2026, 12, 15)


@pytest.fixture
def comida(seed):
    return seed.category("Comida")


def rows(seed):
    return seed.query("SELECT * FROM expenses ORDER BY id")


class TestCreate:
    def test_saves_cents_category_note_and_date(self, web, seed, comida):
        web.post("/gastos", amount="25.000,50", category_id=comida, note="Almuerzo", spent_on="2026-12-03")
        (row,) = rows(seed)
        assert row["amount_cents"] == 2_500_050
        assert row["category_id"] == comida
        assert row["note"] == "Almuerzo"
        assert row["spent_on"] == "2026-12-03"

    def test_date_defaults_to_today_when_empty(self, web, seed, comida, monkeypatch):
        monkeypatch.setattr(expenses_module, "date", FixedDate)
        web.post("/gastos", amount="1000", category_id=comida, spent_on="")
        assert rows(seed)[0]["spent_on"] == "2026-12-15"

    def test_date_defaults_to_today_when_missing(self, web, seed, comida, monkeypatch):
        monkeypatch.setattr(expenses_module, "date", FixedDate)
        web.post("/gastos", amount="1000", category_id=comida)
        assert rows(seed)[0]["spent_on"] == "2026-12-15"

    def test_note_is_optional_and_trimmed(self, web, seed, comida):
        web.post("/gastos", amount="1000", category_id=comida, note="   ")
        assert rows(seed)[0]["note"] == ""

    def test_redirects_with_success_message(self, web, comida):
        response = web.post("/gastos", amount="1000", category_id=comida)
        assert flashes(response.text) == [("ok", "Gasto registrado.")]

    def test_leap_day_is_valid(self, web, seed, comida):
        web.post("/gastos", amount="1000", category_id=comida, spent_on="2028-02-29")
        assert rows(seed)[0]["spent_on"] == "2028-02-29"

    def test_note_length_limit(self, web, seed, comida):
        web.post("/gastos", amount="1000", category_id=comida, note="x" * 200)  # límite
        web.post("/gastos", amount="1000", category_id=comida, note="x" * 201)  # excede
        assert len(rows(seed)) == 1


class TestValidation:
    """Cada entrada inválida: responde 400, explica el error y NO guarda nada."""

    @pytest.mark.parametrize(
        "data, message",
        [
            ({"amount": "abc"}, "Monto inválido"),
            ({"amount": ""}, "Monto inválido"),
            ({"amount": "0"}, "mayor que cero"),
            ({"amount": "-10"}, "Monto inválido"),
            ({"amount": "1,000"}, "Monto inválido"),  # ambiguo
            ({"amount": "10", "category_id": "999"}, "categoría válida"),
            ({"amount": "10", "category_id": ""}, "categoría válida"),
            ({"amount": "10", "category_id": "abc"}, "categoría válida"),
            ({"amount": "10", "spent_on": "2026-13-01"}, "Fecha inválida"),
            ({"amount": "10", "spent_on": "2026-02-30"}, "Fecha inválida"),
            ({"amount": "10", "spent_on": "2026-02-29"}, "Fecha inválida"),  # no bisiesto
            ({"amount": "10", "spent_on": "hoy"}, "Fecha inválida"),
            ({"amount": "10", "note": "x" * 201}, "200 caracteres"),
        ],
    )
    def test_rejected_and_nothing_saved(self, web, seed, comida, data, message):
        data.setdefault("category_id", str(comida))
        response = web.post("/gastos", **data)
        assert response.status_code == 400
        assert message in flashes(response.text)[0][1]
        assert rows(seed) == []

    def test_form_keeps_what_the_user_typed(self, web, comida):
        response = web.post("/gastos", amount="xyz", category_id=comida, note="Mi nota")
        assert 'value="xyz"' in response.text
        assert 'value="Mi nota"' in response.text
        assert f'<option value="{comida}" selected>' in response.text


class TestList:
    def test_newest_first(self, web, seed, comida):
        seed.expense(100, comida, "viejo", "2026-01-01")
        seed.expense(100, comida, "nuevo", "2026-12-01")
        seed.expense(100, comida, "medio", "2026-06-01")
        assert parse_index(web.get("/").text).notes == ["nuevo", "medio", "viejo"]

    def test_same_day_newest_registered_first(self, web, seed, comida):
        seed.expense(100, comida, "primero", "2026-12-01")
        seed.expense(100, comida, "segundo", "2026-12-01")
        assert parse_index(web.get("/").text).notes == ["segundo", "primero"]


class TestCategoryFilter:
    @pytest.fixture
    def data(self, seed):
        self.comida = seed.category("Comida")
        self.bus = seed.category("Transporte")
        seed.expense(10_000, self.comida, "pan")
        seed.expense(20_000, self.bus, "bus")

    def test_filter_returns_only_that_category(self, web, data):
        page = parse_index(web.get(f"/?category_id={self.comida}").text)
        assert page.notes == ["pan"]
        assert page.shown_total == "$ 100"

    def test_unknown_category_falls_back_to_all(self, web, data):
        assert len(parse_index(web.get("/?category_id=999").text).expenses) == 2

    @pytest.mark.parametrize("value", ["abc", "", "1;DROP TABLE expenses", "-1"])
    def test_garbage_category_is_ignored(self, web, data, value):
        assert len(parse_index(web.get(f"/?category_id={value}").text).expenses) == 2


class TestMonthFilter:
    @pytest.fixture
    def data(self, seed):
        cat = seed.category("Comida")
        other = seed.category("Transporte")
        seed.expense(1_000, cat, "nov-ini", "2026-11-01")
        seed.expense(2_000, cat, "nov-fin", "2026-11-30")
        seed.expense(4_000, other, "dic-ini", "2026-12-01")
        seed.expense(8_000, cat, "dic-fin", "2026-12-31")
        seed.expense(16_000, cat, "ene", "2027-01-01")
        self.cat, self.other = cat, other

    def test_month_includes_first_and_last_day_only(self, web, data):
        assert parse_index(web.get("/?month=2026-12").text).notes == ["dic-fin", "dic-ini"]

    def test_february_in_a_leap_year(self, web, seed):
        cat = seed.category("Comida")
        seed.expense(100, cat, "29-feb", "2028-02-29")
        seed.expense(100, cat, "1-mar", "2028-03-01")
        assert parse_index(web.get("/?month=2028-02").text).notes == ["29-feb"]

    def test_month_and_category_combine(self, web, data):
        page = parse_index(web.get(f"/?month=2026-12&category_id={self.other}").text)
        assert page.notes == ["dic-ini"]

    def test_month_without_expenses_is_empty_but_valid(self, web, data):
        page = parse_index(web.get("/?month=2025-05").text)
        assert page.expenses == []
        assert "2025-05" in page.months  # el selector no pierde el mes elegido

    @pytest.mark.parametrize("bad", ["2026-13", "abc", "2026-1", "x' OR '1'='1"])
    def test_invalid_month_is_ignored(self, web, data, bad):
        assert len(parse_index(web.get(f"/?month={bad}").text).expenses) == 5

    def test_selector_lists_months_with_expenses_newest_first(self, web, data):
        assert parse_index(web.get("/").text).months == ["2027-01", "2026-12", "2026-11"]


class TestDelete:
    def test_deletes_only_the_target(self, web, seed, comida):
        keep = seed.expense(100, comida, "quedarse")
        drop = seed.expense(200, comida, "borrar")
        response = web.post(f"/gastos/{drop}/borrar")
        assert [r["id"] for r in rows(seed)] == [keep]
        assert flashes(response.text) == [("ok", "Gasto borrado.")]

    def test_deleting_a_middle_expense_keeps_older_and_newer(self, web, seed, comida):
        """Evita un DELETE demasiado amplio (p. ej. 'id >= x' borraría también los posteriores)."""
        first = seed.expense(100, comida, "primero")
        middle = seed.expense(200, comida, "medio")
        last = seed.expense(300, comida, "ultimo")
        web.post(f"/gastos/{middle}/borrar")
        assert [r["id"] for r in rows(seed)] == [first, last]
        assert seed.total_cents() == 400

    def test_delete_twice_gives_404_second_time(self, web, seed, comida):
        exp = seed.expense(100, comida)
        assert web.post(f"/gastos/{exp}/borrar").status_code == 200
        assert web.post(f"/gastos/{exp}/borrar").status_code == 404

    def test_delete_unknown_id_is_404(self, web):
        assert web.post("/gastos/999/borrar").status_code == 404

    def test_redirect_keeps_active_filters(self, web, seed, comida):
        exp = seed.expense(100, comida, spent_on="2026-12-01")
        response = web.post(
            f"/gastos/{exp}/borrar", follow=False, filter_id=str(comida), filter_month="2026-12"
        )
        assert response.status_code == 302
        assert f"category_id={comida}" in response.location
        assert "month=2026-12" in response.location

    def test_redirect_ignores_malicious_month(self, web, seed, comida):
        exp = seed.expense(100, comida)
        response = web.post(f"/gastos/{exp}/borrar", follow=False, filter_month="<script>")
        assert "script" not in response.location
