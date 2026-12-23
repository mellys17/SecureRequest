
"""Pruebas del aprovisionamiento temporal de usuarios."""

import secrets

import pytest
from argon2 import PasswordHasher
from sqlalchemy.exc import SQLAlchemyError

import app.bootstrap_users as bootstrap
from app.models import User, db


ACCOUNTS = {
    "administrador": ("BOOTSTRAP_ADMIN_PASSWORD", "admin"),
    **{
        f"trabajador{i}": (
            f"BOOTSTRAP_EMPLOYEE{i}_PASSWORD",
            "employee",
        )
        for i in range(1, 5)
    },
}


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for variable, _ in ACCOUNTS.values():
        monkeypatch.delenv(variable, raising=False)


@pytest.fixture
def configured_accounts(monkeypatch):
    passwords = {}

    for username, (variable, _) in ACCOUNTS.items():
        password = secrets.token_urlsafe(24)
        passwords[username] = password
        monkeypatch.setenv(variable, password)

    return passwords


@pytest.fixture
def isolated_bootstrap(app, monkeypatch):
    monkeypatch.setattr(bootstrap, "create_app", lambda: app)
    return app


def test_bootstrap_disabled(monkeypatch, capsys):
    def unexpected_app():
        pytest.fail("No debe inicializar la aplicación.")

    monkeypatch.setattr(bootstrap, "create_app", unexpected_app)

    bootstrap.bootstrap_users()

    assert "deshabilitado" in capsys.readouterr().out


def test_bootstrap_incomplete(monkeypatch):
    monkeypatch.setenv(
        "BOOTSTRAP_ADMIN_PASSWORD",
        secrets.token_urlsafe(24),
    )

    with pytest.raises(SystemExit, match="Falta configurar"):
        bootstrap.bootstrap_users()


def test_bootstrap_short_password(configured_accounts, monkeypatch):
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "x")

    with pytest.raises(SystemExit, match="Longitud"):
        bootstrap.bootstrap_users()


def test_bootstrap_long_password(configured_accounts, monkeypatch):
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "x" * 129)

    with pytest.raises(SystemExit, match="Longitud"):
        bootstrap.bootstrap_users()


def test_bootstrap_duplicate_passwords(
    configured_accounts, monkeypatch
):
    monkeypatch.setenv(
        "BOOTSTRAP_EMPLOYEE1_PASSWORD",
        configured_accounts["administrador"],
    )

    with pytest.raises(SystemExit, match="diferentes"):
        bootstrap.bootstrap_users()


def test_bootstrap_invalid_username(
    configured_accounts, monkeypatch
):
    monkeypatch.setattr(bootstrap, "USERNAME_PATTERN", r"^$")

    with pytest.raises(SystemExit, match="usuario no válido"):
        bootstrap.bootstrap_users()


def test_bootstrap_creates_accounts(
    isolated_bootstrap, configured_accounts, capsys
):
    bootstrap.bootstrap_users()

    with isolated_bootstrap.app_context():
        users = db.session.scalars(
            db.select(User).where(
                User.username.in_(list(ACCOUNTS))
            )
        ).all()

        assert len(users) == 5

        for user in users:
            assert user.role == ACCOUNTS[user.username][1]
            assert user.password_hash.startswith("$argon2id$")
            assert PasswordHasher().verify(
                user.password_hash,
                configured_accounts[user.username],
            )

    assert "Cuentas creadas: 5" in capsys.readouterr().out


def test_bootstrap_idempotent(
    isolated_bootstrap, configured_accounts, monkeypatch, capsys
):
    bootstrap.bootstrap_users()

    with isolated_bootstrap.app_context():
        original = {
            user.username: user.password_hash
            for user in db.session.scalars(
                db.select(User).where(
                    User.username.in_(list(ACCOUNTS))
                )
            ).all()
        }

    for variable, _ in ACCOUNTS.values():
        monkeypatch.setenv(variable, secrets.token_urlsafe(24))

    bootstrap.bootstrap_users()

    with isolated_bootstrap.app_context():
        current = {
            user.username: user.password_hash
            for user in db.session.scalars(
                db.select(User).where(
                    User.username.in_(list(ACCOUNTS))
                )
            ).all()
        }

        assert len(current) == 5
        assert current == original

    output = capsys.readouterr().out
    assert "Cuentas creadas: 0" in output
    assert "Cuentas existentes sin cambios: 5" in output


def test_bootstrap_role_conflict(
    isolated_bootstrap, configured_accounts
):
    with isolated_bootstrap.app_context():
        db.session.add(
            User(
                username="trabajador4",
                role="admin",
                password_hash=bootstrap.hash_password(
                    secrets.token_urlsafe(24)
                ),
            )
        )
        db.session.commit()

    with pytest.raises(SystemExit, match="No se pudo completar"):
        bootstrap.bootstrap_users()

    with isolated_bootstrap.app_context():
        users = db.session.scalars(
            db.select(User).where(
                User.username.in_(list(ACCOUNTS))
            )
        ).all()

        assert len(users) == 1
        assert users[0].username == "trabajador4"
        assert users[0].role == "admin"


def test_bootstrap_database_error(
    isolated_bootstrap, configured_accounts, monkeypatch
):
    def failing_commit():
        raise SQLAlchemyError("Error simulado")

    monkeypatch.setattr(db.session, "commit", failing_commit)

    with pytest.raises(SystemExit, match="No se pudo completar"):
        bootstrap.bootstrap_users()

    with isolated_bootstrap.app_context():
        users = db.session.scalars(
            db.select(User).where(
                User.username.in_(list(ACCOUNTS))
            )
        ).all()

        assert len(users) == 0
