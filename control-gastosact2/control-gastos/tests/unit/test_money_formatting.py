"""format_money: de centavos a texto para mostrar, y ida y vuelta con parse_amount."""
import pytest

from app.utils import format_money, parse_amount


@pytest.mark.parametrize(
    "cents, expected",
    [
        (0, "$ 0"),
        (1, "$ 0,01"),
        (5, "$ 0,05"),
        (50, "$ 0,50"),
        (100, "$ 1"),
        (99_999, "$ 999,99"),
        (100_000, "$ 1.000"),
        (2_500_000, "$ 25.000"),  # sin decimales si son cero
        (2_500_050, "$ 25.000,50"),
        (125_000_050, "$ 1.250.000,50"),
        (100_000_000_000_000, "$ 1.000.000.000.000"),
    ],
)
def test_format_money(cents, expected):
    assert format_money(cents) == expected


@pytest.mark.parametrize(
    "cents", [1, 5, 10, 99, 100, 101, 999, 1_000, 99_999, 100_000, 123_456_789, 2_500_050]
)
def test_roundtrip_format_then_parse(cents):
    """Lo que la app muestra se puede volver a escribir y da el mismo valor."""
    shown = format_money(cents).removeprefix("$ ")
    assert parse_amount(shown) == cents
