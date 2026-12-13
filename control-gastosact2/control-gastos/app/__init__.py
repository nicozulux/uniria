import os
import secrets

from flask import Flask, abort, request, send_from_directory, session

from . import db
from .utils import format_money


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "clave-solo-para-desarrollo"),
        DATABASE=os.path.join(app.instance_path, "gastos.db"),
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)
    db.init_app(app)
    app.add_template_filter(format_money, "money")

    from .routes import categories, expenses

    app.add_template_filter(expenses.month_label, "month_label")

    app.register_blueprint(expenses.bp)
    app.register_blueprint(categories.bp)

    # Los navegadores piden /favicon.ico por su cuenta: se sirve el mismo icono.
    @app.get("/favicon.ico")
    def favicon():
        return send_from_directory(
            app.static_folder, "favicon.svg", mimetype="image/svg+xml"
        )

    # Protección CSRF mínima: todo POST debe traer el token de la sesión.
    def csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(16)
        return session["csrf_token"]

    @app.before_request
    def check_csrf():
        if request.method == "POST":
            expected = session.get("csrf_token")
            if not expected or request.form.get("csrf_token") != expected:
                abort(400, "Token inválido. Recarga la página e inténtalo de nuevo.")

    app.jinja_env.globals["csrf_token"] = csrf_token

    return app
