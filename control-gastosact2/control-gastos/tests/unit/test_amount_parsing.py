"""parse_amount: del texto que escribe el usuario a centavos enteros.

Convención local: punto = miles, coma = decimales.
Lo ambiguo se rechaza en vez de adivinar (p. ej. "1,000").
"""
import pytest

from app.utils import MAX_CENTS, parse_amount


@pytest.mark.parametrize(
    "text, cents",
    [
        # --- enteros, con y sin separador de miles
        ("1", 100),
        ("25000", 2_500_000),
        ("25.000", 2_500_000),
        ("1.250.000", 125_000_000),
        # --- decimales con coma (formato local)
        ("12,5", 1_250),  # un decimal se completa: 12,50
        ("12,50", 1_250),
        ("0,01", 1),  # el mínimo posible: un centavo
        ("0,5", 50),
        ("1.250.000,50", 125_000_050),
        ("25.000,5", 2_500_050),
        # --- decimales con punto (sin separador de miles)
        ("12.5", 1_250),
        ("12.50", 1_250),
        ("0.99", 99),
        ("25.00", 2_500),  # dos decimales: es decimal, no miles
        # --- limpieza de entrada
        ("  25.000  ", 2_500_000),
        ("$25.000", 2_500_000),
        ("$ 3.000", 300_000),
        ("0001", 100),  # ceros a la izquierda
    ],
)
def test_valid_amounts(text, cents):
    assert parse_amount(text) == cents


@pytest.mark.parametrize(
    "text",
    [
        # --- vacíos
        "",
        "   ",
        None,
        # --- cero y negativos
        "0",
        "0,00",
        "0.0",
        "-5",
        "-0,01",
        "+5",
        # --- no numéricos
        "abc",
        "12a",
        "1e3",
        "nan",
        "inf",
        "١٢",  # dígitos arábigos: no son 0-9
        # --- ambiguos: no se adivina
        "1,000",  # ¿mil con coma o uno con tres decimales?
        "12,345",  # tres decimales
        "1.2.3",
        "1.000.00",  # miles mal agrupados
        "1,2,3",
        "1.000,",  # coma sin decimales
        "12.",
        ".5",
        ",5",
        # --- más de dos decimales
        "1,234",
        "0,001",
        # --- grupos de miles incompletos
        "1.00.000",
        "10.0000",
    ],
)
def test_invalid_amounts(text):
    with pytest.raises(ValueError):
        parse_amount(text)


def test_error_message_is_user_friendly():
    with pytest.raises(ValueError, match="Monto inválido"):
        parse_amount("abc")


class TestUpperLimit:
    """El tope evita desbordes y montos absurdos (un billón de pesos)."""

    def test_exactly_at_the_limit_is_valid(self):
        assert parse_amount("1.000.000.000.000") == MAX_CENTS

    def test_one_cent_over_the_limit_is_rejected(self):
        with pytest.raises(ValueError, match="razonable"):
            parse_amount("1.000.000.000.000,01")

    def test_absurdly_long_number_is_rejected_not_crashing(self):
        with pytest.raises(ValueError, match="razonable"):
            parse_amount("9" * 5000)


def test_result_is_always_an_int():
    # Garantiza que nunca se cuela un float (riesgo de errores de redondeo).
    assert type(parse_amount("0,1")) is int
    assert type(parse_amount("19,99")) is int
