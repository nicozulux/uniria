import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..db import get_db

bp = Blueprint("categories", __name__, url_prefix="/categorias")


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
    name = " ".join(request.form.get("name", "").split())

    if not name or len(name) > 50:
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
