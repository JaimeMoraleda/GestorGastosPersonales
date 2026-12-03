"""Conversión de importes entre euros (float) y céntimos (entero).

La base de datos guarda los importes en céntimos enteros para que las
sumas sean exactas (con float, 0.1 + 0.2 no es 0.3).
"""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation


def to_cents(amount):
    """Euros -> céntimos enteros, redondeando al céntimo más cercano.

    Se usa Decimal para que 2.675 sea 268 céntimos (lo que espera una
    persona) y no 267 por el error de representación de los float.
    """

    try:
        euros = Decimal(str(amount))
        cents = (euros * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP)
        return int(cents)
    except (InvalidOperation, ValueError, OverflowError):
        raise ValueError("El importe no es un número válido.")


def from_cents(cents):
    """Céntimos enteros -> euros (float)."""
    return cents / 100