from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..db import get_db
from ..utils import parse_amount

bp = Blueprint("expenses", __name__)


def _render_index(selected_id=None, form=None):
    """Arma la página principal: formulario, totales y listado."""
    db = get_db()

    categories = db.execute("SELECT id, name FROM categories ORDER BY name").fetchall()
    if selected_id not in {c["id"] for c in categories}:
        selected_id = None  # filtro inexistente: se muestran todos

    totals = db.execute(
        """
        SELECT c.id, c.name, COALESCE(SUM(e.amount_cents), 0) AS total
        FROM categories c
        LEFT JOIN expenses e ON e.category_id = c.id
        GROUP BY c.id
        ORDER BY total DESC, c.name
        """
    ).fetchall()
    grand_total = sum(row["total"] for row in totals)

    query = """
        SELECT e.id, e.amount_cents, e.note, e.spent_on, c.name AS category
        FROM expenses e
        JOIN categories c ON c.id = e.category_id
    """
    params = ()
    if selected_id is not None:
        query += " WHERE e.category_id = ?"
        params = (selected_id,)
    query += " ORDER BY e.spent_on DESC, e.id DESC"
    expenses = db.execute(query, params).fetchall()

    return render_template(
        "index.html",
        categories=categories,
        totals=totals,
        grand_total=grand_total,
        expenses=expenses,
        filtered_total=sum(row["amount_cents"] for row in expenses),
        selected_id=selected_id,
        form=form or {},
        today=date.today().isoformat(),
    )


@bp.get("/")
def index():
    return _render_index(selected_id=request.args.get("category_id", type=int))


@bp.post("/gastos")
def create_expense():
    db = get_db()
    form = request.form
    category_id = form.get("category_id", type=int)
    note = form.get("note", "").strip()

    try:
        amount_cents = parse_amount(form.get("amount"))

        valid_ids = {row["id"] for row in db.execute("SELECT id FROM categories")}
        if category_id not in valid_ids:
            raise ValueError("Selecciona una categoría válida.")

        if len(note) > 200:
            raise ValueError("La nota admite máximo 200 caracteres.")

        try:
            raw_date = form.get("spent_on") or date.today().isoformat()
            spent_on = date.fromisoformat(raw_date).isoformat()
        except ValueError:
            raise ValueError("Fecha inválida.") from None
    except ValueError as error:
        flash(str(error), "error")
        return _render_index(form=form), 400  # conserva lo que se escribió

    with db:
        db.execute(
            "INSERT INTO expenses (amount_cents, category_id, note, spent_on)"
            " VALUES (?, ?, ?, ?)",
            (amount_cents, category_id, note, spent_on),
        )
    flash("Gasto registrado.", "ok")
    return redirect(url_for("expenses.index"))


@bp.post("/gastos/<int:expense_id>/borrar")
def delete_expense(expense_id):
    db = get_db()
    with db:
        cursor = db.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    if cursor.rowcount == 0:
        abort(404)

    flash("Gasto borrado.", "ok")
    # Vuelve al mismo filtro que estaba activo.
    return redirect(
        url_for("expenses.index", category_id=request.form.get("filter_id", type=int))
    )
