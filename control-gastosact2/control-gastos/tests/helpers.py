"""Utilidades para leer el HTML que devuelve la aplicación.

Se usan expresiones regulares en vez de una librería de HTML para no añadir
dependencias: las plantillas son pequeñas y estables.
"""
import re
from dataclasses import dataclass, field
from html import unescape

_TOKEN = re.compile(r'name="csrf_token" value="(\w+)"')
_FLASH = re.compile(r'<p class="flash (\w+)"[^>]*>(.*?)</p>', re.S)
_GRAND_TOTAL = re.compile(r'<section class="card total">.*?<strong>(.*?)</strong>', re.S)
_SHOWN_TOTAL = re.compile(r"Total mostrado: <strong>(.*?)</strong>")
_CATEGORY_TABLE = re.compile(r"<h2>Acumulado por categoría.*?<tbody>(.*?)</tbody>", re.S)
_CATEGORY_ROW = re.compile(
    r'<td><a [^>]*>(.*?)</a></td>\s*<td class="num">(.*?)</td>', re.S
)
_EXPENSE_TABLE = re.compile(r"<h2>Gastos</h2>.*?<tbody>(.*?)</tbody>", re.S)
_EXPENSE_ROW = re.compile(
    r'<tr>\s*<td class="nowrap">(.*?)</td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*'
    r'<td class="num">(.*?)</td>.*?/gastos/(\d+)/borrar',
    re.S,
)
_MONTH_OPTIONS = re.compile(r'<select id="month".*?</select>', re.S)
_OPTION_VALUE = re.compile(r'<option value="([^"]*)"')


@dataclass
class ExpenseRow:
    date: str
    category: str
    note: str
    amount: str
    id: int


@dataclass
class IndexPage:
    grand_total: str
    by_category: dict = field(default_factory=dict)  # {"Comida": "$ 25.000"}
    shown_total: str | None = None  # None cuando no hay gastos que mostrar
    expenses: list = field(default_factory=list)  # list[ExpenseRow]
    months: list = field(default_factory=list)  # valores del selector de mes

    @property
    def notes(self):
        return [row.note for row in self.expenses]


def csrf_token(html):
    return _TOKEN.search(html).group(1)


def flashes(html):
    """Mensajes flash como lista de (tipo, texto)."""
    return [(kind, unescape(text.strip())) for kind, text in _FLASH.findall(html)]


def parse_index(html):
    """Extrae de la página principal los totales, categorías y gastos visibles."""
    table = _CATEGORY_TABLE.search(html)
    shown = _SHOWN_TOTAL.search(html)
    expenses = _EXPENSE_TABLE.search(html)
    months = _MONTH_OPTIONS.search(html)
    return IndexPage(
        grand_total=unescape(_GRAND_TOTAL.search(html).group(1)),
        by_category={
            unescape(name): unescape(total)
            for name, total in _CATEGORY_ROW.findall(table.group(1))
        }
        if table
        else {},
        shown_total=unescape(shown.group(1)) if shown else None,
        expenses=[
            ExpenseRow(*(unescape(v) for v in row[:4]), int(row[4]))
            for row in _EXPENSE_ROW.findall(expenses.group(1))
        ]
        if expenses
        else [],
        months=[v for v in _OPTION_VALUE.findall(months.group(0)) if v]
        if months
        else [],
    )
