"""El esquema SQLite se defiende solo: sus reglas valen aunque falle la validación web."""
import sqlite3

import pytest


def test_tables_are_created_on_startup(seed):
    tables = {r["name"] for r in seed.query("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"categories", "expenses"} <= tables


def test_init_is_idempotent_and_keeps_data(app, seed, tmp_path):
    """Arrancar la app dos veces sobre la misma BD no borra datos."""
    from app import create_app

    seed.category("Comida")
    create_app({"TESTING": True, "DATABASE": app.config["DATABASE"]})
    assert seed.scalar("SELECT COUNT(*) FROM categories") == 1


def test_category_name_is_unique_ignoring_case(seed):
    seed.category("Comida")
    with pytest.raises(sqlite3.IntegrityError):
        seed.category("COMIDA")


@pytest.mark.parametrize("cents", [0, -1, -2_500_000])
def test_amount_must_be_positive(seed, cents):
    cat = seed.category("Comida")
    with pytest.raises(sqlite3.IntegrityError):
        seed.expense(cents, cat)


def test_expense_requires_existing_category(seed):
    with pytest.raises(sqlite3.IntegrityError):
        seed.expense(100, category_id=999)


def test_category_with_expenses_cannot_be_deleted(seed):
    """ON DELETE RESTRICT: red de seguridad bajo la validación de la ruta."""
    cat = seed.category("Comida")
    seed.expense(100, cat)
    with pytest.raises(sqlite3.IntegrityError):
        seed._run("DELETE FROM categories WHERE id = ?", (cat,))


def test_amounts_are_stored_as_integers(seed):
    cat = seed.category("Comida")
    seed.expense(1_999, cat)
    assert seed.scalar("SELECT typeof(amount_cents) FROM expenses") == "integer"


def test_each_test_gets_a_fresh_empty_database(seed):
    # Si el aislamiento fallara, verías datos de otras pruebas aquí.
    assert seed.scalar("SELECT COUNT(*) FROM categories") == 0
    assert seed.scalar("SELECT COUNT(*) FROM expenses") == 0
