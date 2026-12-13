import sqlite3

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..db import get_db

bp = Blueprint("categories", __name__, url_prefix="/categorias")


def _clean_name():
    """Nombre normalizado, o '' si es inválido."""
    name = " ".join(request.form.get("name", "").split())
    return name if 0 < len(name) <= 50 else ""


def _get_category_or_404(category_id):
    category = get_db().execute(
        "SELECT id, name FROM categories WHERE id = ?", (category_id,)
    ).fetchone()
    if category is None:
        abort(404)
    return category


@bp.get("/")
def list_categories():
    categories = get_db().execute(
        """
        SELECT c.id, c.name, COUNT(e.id) AS expense_count
        FROM categories c
        LEFT JOIN expenses e ON e.category_id = c.id
        GROUP BY c.id
        ORDER BY c.name
        """
    ).fetchall()
    return render_template("categories.html", categories=categories)


@bp.post("/")
def create_category():
    name = _clean_name()

    if not name:
        flash("El nombre es obligatorio (máximo 50 caracteres).", "error")
    else:
        db = get_db()
        try:
            with db:
                db.execute("INSERT INTO categories (name) VALUES (?)", (name,))
            flash(f"Categoría «{name}» creada.", "ok")
        except sqlite3.IntegrityError:
            flash(f"La categoría «{name}» ya existe.", "error")

    return redirect(url_for("categories.list_categories"))


@bp.post("/<int:category_id>/editar")
def rename_category(category_id):
    category = _get_category_or_404(category_id)
    name = _clean_name()

    if not name:
        flash("El nombre es obligatorio (máximo 50 caracteres).", "error")
    else:
        db = get_db()
        try:
            with db:
                db.execute(
                    "UPDATE categories SET name = ? WHERE id = ?", (name, category_id)
                )
            flash(f"Categoría «{category['name']}» renombrada a «{name}».", "ok")
        except sqlite3.IntegrityError:
            flash(f"Ya existe una categoría llamada «{name}».", "error")

    return redirect(url_for("categories.list_categories"))


@bp.post("/<int:category_id>/borrar")
def delete_category(category_id):
    category = _get_category_or_404(category_id)
    db = get_db()

    try:
        with db:
            # Se comprueba y se borra en la misma transacción.
            used = db.execute(
                "SELECT COUNT(*) FROM expenses WHERE category_id = ?", (category_id,)
            ).fetchone()[0]
            if used:
                raise sqlite3.IntegrityError
            db.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        flash(f"Categoría «{category['name']}» borrada.", "ok")
    except sqlite3.IntegrityError:
        # También cubre la restricción ON DELETE RESTRICT de la base de datos.
        flash(
            f"No se puede borrar «{category['name']}»: tiene gastos registrados. "
            "Borra o reasigna esos gastos primero.",
            "error",
        )

    return redirect(url_for("categories.list_categories"))
