"""Fábrica Flask y configuración central de seguridad."""
import logging
import os
import re
import secrets
from datetime import datetime, timedelta, timezone

import click
from flask import Flask, g, render_template, request
from flask_wtf import CSRFProtect
from sqlalchemy.exc import ArgumentError, SQLAlchemyError
from sqlalchemy.engine import make_url
from werkzeug.middleware.proxy_fix import ProxyFix

from .forms import USERNAME_PATTERN
from .models import User, db
from .security import hash_password, load_identity, log_event

csrf = CSRFProtect()


class SafeFlask(Flask):
    def log_exception(self, exc_info):
        # No imprimir excepciones completas, SQL ni valores de parámetros.
        self.logger.error("event=unhandled_exception type=%s", type(exc_info[1]).__name__)


def database_url(value, production):
    if value.startswith("postgres://"):
        value = "postgresql+psycopg://" + value[len("postgres://"):]
    elif value.startswith("postgresql://"):
        value = "postgresql+psycopg://" + value[len("postgresql://"):]
    try:
        url = make_url(value)
    except (ArgumentError, ValueError):
        raise RuntimeError("DATABASE_URL no tiene un formato válido.") from None
    if production:
        if url.drivername != "postgresql+psycopg":
            raise RuntimeError("Producción requiere PostgreSQL con psycopg.")
        mode = url.query.get("sslmode", "require")
        if mode not in {"require", "verify-ca", "verify-full"}:
            raise RuntimeError("Producción requiere TLS en PostgreSQL.")
        url = url.update_query_dict({"sslmode": mode})
    elif url.get_backend_name() not in {"postgresql", "sqlite"}:
        raise RuntimeError("Base de datos no admitida.")
    return url


def create_app(test_config=None):
    app = SafeFlask(__name__)
    mode = os.environ.get("APP_ENV", "production")
    if mode not in {"local", "production"}:
        raise RuntimeError("APP_ENV debe ser local o production.")
    production = mode == "production" and test_config is None
    hosts = os.environ.get("APP_HOST") or os.environ.get("RENDER_EXTERNAL_HOSTNAME")
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True, "hide_parameters": True},
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SECURE=production,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_NAME="securerequest_session",
        SESSION_REFRESH_EACH_REQUEST=False,
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
        SESSION_TTL=1800,
        WTF_CSRF_TIME_LIMIT=1800,
        MAX_CONTENT_LENGTH=32 * 1024,
        MAX_FORM_MEMORY_SIZE=32 * 1024,
        LOGIN_LIMIT=5,
        WRITE_LIMIT=20,
        PRODUCTION=production,
        DEBUG=False,
        TRUSTED_HOSTS=[hosts] if hosts else (None if production else ["localhost", "127.0.0.1"]),
    )
    if test_config is not None:
        app.config.update(test_config)
    if not isinstance(app.config["SECRET_KEY"], str) or len(app.config["SECRET_KEY"]) < 32:
        raise RuntimeError("Configura SECRET_KEY aleatoria de al menos 32 caracteres.")
    if not app.config["SQLALCHEMY_DATABASE_URI"]:
        raise RuntimeError("Configura DATABASE_URL.")
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url(
        app.config["SQLALCHEMY_DATABASE_URI"], production)
    app.config["DUMMY_PASSWORD_HASH"] = hash_password(secrets.token_urlsafe(32))
    # Solo habilitar si el servicio está detrás de un proxy confiable que
    # sanitiza los encabezados reenviados; nunca en acceso directo.
    if production and os.environ.get("TRUST_PROXY") == "1":
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
    app.logger.setLevel(logging.INFO)
    db.init_app(app)
    csrf.init_app(app)

    @app.before_request
    def identity():
        if request.endpoint in {"static", "web.health"}:
            g.user = None
            return
        load_identity()

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; style-src 'self'; img-src 'self'; "
            "font-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
        )
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        if response.status_code == 429:
            response.headers["Retry-After"] = "60"
        return response

    @app.template_filter("date")
    def display_date(timestamp):
        if not timestamp:
            return "—"
        return datetime.fromtimestamp(timestamp, timezone.utc).strftime("%d/%m/%Y %H:%M UTC")

    @app.context_processor
    def ui_labels():
        return {"status_labels": {"pending": "Pendiente", "approved": "Aprobada",
                                  "rejected": "Rechazada"}}

    @app.errorhandler(SQLAlchemyError)
    def database_error(error):
        db.session.rollback()
        g.user = None
        app.logger.error("event=database_error type=%s", type(error).__name__)
        if request.endpoint == "web.health":
            return {"status": "unavailable"}, 503
        return render_template("error.html", code=503,
                               message="Servicio temporalmente no disponible."), 503

    messages = {
        400: "La solicitud no es válida o ha expirado.",
        403: "No tienes permiso para realizar esta acción.",
        404: "No se encontró el recurso solicitado.",
        405: "Método no permitido.",
        409: "La solicitud ya no está pendiente. Actualiza la página.",
        413: "La petición supera el tamaño permitido.",
        429: "Demasiados intentos. Espera un minuto antes de volver a intentar.",
        500: "Ocurrió un error interno. Intenta más tarde.",
    }

    def handle_error(error):
        code = error.code
        if code == 400:
            log_event("invalid_request")
        if code == 500:
            db.session.rollback()
        return render_template("error.html", code=code, message=messages[code]), code

    for code in messages:
        app.register_error_handler(code, handle_error)

    @app.cli.command("init-db")
    def init_db():
        """Crea tablas si no existen."""
        try:
            db.create_all()
        except SQLAlchemyError:
            raise click.ClickException("No se pudo inicializar la base de datos.") from None
        click.echo("Base de datos inicializada.")

    @app.cli.command("create-user")
    @click.argument("username")
    @click.option("--role", type=click.Choice(["employee", "admin"]), required=True)
    def create_user(username, role):
        """Crea una cuenta ficticia; la contraseña se pide por terminal."""
        username = username.strip().lower()
        if not re.fullmatch(USERNAME_PATTERN, username):
            raise click.ClickException("Usuario: 3 a 40 caracteres (letras, números, . _ -).")
        password = click.prompt("Contraseña", hide_input=True, confirmation_prompt=True)
        if not 12 <= len(password) <= 128:
            raise click.ClickException("Contraseña: entre 12 y 128 caracteres.")
        if db.session.scalar(db.select(User).where(User.username == username)):
            raise click.ClickException("La cuenta ya existe.")
        db.session.add(User(username=username, role=role, password_hash=hash_password(password)))
        db.session.commit()
        click.echo("Cuenta creada.")

    from .auth import bp as auth_bp
    from .routes import bp as web_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(web_bp)
    return app
