
"""Aprovisionamiento temporal de cuentas para producción."""
import os
import re

from sqlalchemy.exc import SQLAlchemyError

from . import create_app
from .forms import USERNAME_PATTERN
from .models import User, db
from .security import hash_password


def bootstrap_users():
    accounts = (
        ("administrador", "BOOTSTRAP_ADMIN_PASSWORD", "admin"),
        ("trabajador1", "BOOTSTRAP_EMPLOYEE1_PASSWORD", "employee"),
        ("trabajador2", "BOOTSTRAP_EMPLOYEE2_PASSWORD", "employee"),
        ("trabajador3", "BOOTSTRAP_EMPLOYEE3_PASSWORD", "employee"),
        ("trabajador4", "BOOTSTRAP_EMPLOYEE4_PASSWORD", "employee"),
    )

    if not any(variable in os.environ for _, variable, _ in accounts):
        print("Aprovisionamiento de usuarios deshabilitado.")
        return

    validated = []

    for username, variable, role in accounts:
        password = os.environ.get(variable)

        if not password:
            raise SystemExit(
                f"Falta configurar la variable {variable}."
            )

        if not re.fullmatch(USERNAME_PATTERN, username):
            raise SystemExit("Nombre de usuario no válido.")

        if not 12 <= len(password) <= 128:
            raise SystemExit(
                f"Longitud de contraseña no válida: {variable}."
            )

        validated.append((username, password, role))

    if len({password for _, password, _ in validated}) != len(validated):
        raise SystemExit(
            "Todas las cuentas deben tener contraseñas diferentes."
        )

    app = create_app()

    with app.app_context():
        created = 0
        existing_count = 0

        try:
            for username, password, role in validated:
                existing = db.session.scalar(
                    db.select(User).where(User.username == username)
                )

                if existing is not None:
                    if existing.role != role:
                        raise SystemExit(
                            "Conflicto con el rol de una cuenta existente."
                        )

                    existing_count += 1
                    continue

                db.session.add(
                    User(
                        username=username,
                        role=role,
                        password_hash=hash_password(password),
                    )
                )

                created += 1

            db.session.commit()

        except (SQLAlchemyError, SystemExit):
            db.session.rollback()
            raise SystemExit(
                "No se pudo completar el aprovisionamiento."
            ) from None

        print("Aprovisionamiento de usuarios completado.")
        print(f"Cuentas creadas: {created}")
        print(f"Cuentas existentes sin cambios: {existing_count}")


if __name__ == "__main__":
    bootstrap_users()
