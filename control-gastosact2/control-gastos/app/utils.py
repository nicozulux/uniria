import re

# 25.000  |  1.250.000,50   (punto de miles, coma decimal)
_THOUSANDS = re.compile(r"[0-9]{1,3}(\.[0-9]{3})+(,[0-9]{1,2})?")
# 25000  |  12,50  |  12.50  (sin separador de miles)
_PLAIN = re.compile(r"[0-9]+([.,][0-9]{1,2})?")

MAX_CENTS = 10**14  # tope de seguridad: un billón


def parse_amount(text):
    """Convierte el texto de un monto a centavos. Lanza ValueError si no es válido."""
    value = (text or "").strip().replace("$", "").replace(" ", "")

    if len(value) > 30:  # evita convertir textos enormes (y su error interno)
        raise ValueError("El monto debe ser mayor que cero y razonable.")

    if _THOUSANDS.fullmatch(value):
        value = value.replace(".", "")
    elif not _PLAIN.fullmatch(value):
        raise ValueError("Monto inválido. Ejemplos válidos: 25000, 25.000 o 12,50.")

    whole, _, decimals = value.replace(",", ".").partition(".")
    cents = int(whole) * 100 + int(decimals.ljust(2, "0"))

    if not 0 < cents <= MAX_CENTS:
        raise ValueError("El monto debe ser mayor que cero y razonable.")
    return cents


def format_money(cents):
    """2500050 -> '$ 25.000,50' ; 2500000 -> '$ 25.000'"""
    whole, decimals = divmod(cents, 100)
    text = f"{whole:,}".replace(",", ".")
    if decimals:
        text += f",{decimals:02d}"
    return f"$ {text}"
