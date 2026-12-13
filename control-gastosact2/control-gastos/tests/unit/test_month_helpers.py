"""Helpers del filtro por mes (puros, sin base de datos)."""
import pytest

from app.routes.expenses import _clean_month, month_label


@pytest.mark.parametrize(
    "value, expected",
    [
        ("2026-12", "2026-12"),
        ("2026-01", "2026-01"),
        (None, None),
        ("", None),
        ("2026-13", None),  # mes 13
        ("2026-00", None),
        ("2026-1", None),  # falta el cero
        ("26-12", None),
        ("2026-12-01", None),  # una fecha completa no es un mes
        ("abc", None),
        ("2026-12'; DROP TABLE expenses;--", None),
    ],
)
def test_clean_month(value, expected):
    assert _clean_month(value) == expected


@pytest.mark.parametrize(
    "month, label",
    [("2026-01", "enero 2026"), ("2026-09", "septiembre 2026"), ("2027-12", "diciembre 2027")],
)
def test_month_label(month, label):
    assert month_label(month) == label
