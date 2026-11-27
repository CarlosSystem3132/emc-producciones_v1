"""Crea el usuario administrador inicial del sistema.

Uso (desde la carpeta `backend/`):

    python scripts/seed_admin.py --email admin@emc.bo --password "********"

Si no se indican, se toman de las variables de entorno ADMIN_EMAIL,
ADMIN_PASSWORD y ADMIN_NOMBRE. La contraseña se pide por consola si no
se proporciona por ningún medio.

Este script es idempotente: si ya existe un usuario con ese correo,
no crea otro.
"""

import argparse
import getpass
import os
import sys
from pathlib import Path

# Permite ejecutar el script directamente: `python scripts/seed_admin.py`
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import SessionLocal  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models.enums import EstadoUsuario, RolUsuario  # noqa: E402
from app.models.usuario import Usuario  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Crea el administrador inicial")
    parser.add_argument("--email", default=os.getenv("ADMIN_EMAIL"))
    parser.add_argument("--password", default=os.getenv("ADMIN_PASSWORD"))
    parser.add_argument("--nombre", default=os.getenv("ADMIN_NOMBRE", "Administrador"))
    args = parser.parse_args()

    if not args.email:
        parser.error("Indica --email o define la variable ADMIN_EMAIL")

    password = args.password
    if not password:
        password = getpass.getpass("Contraseña del administrador (mín. 8 caracteres): ")
    if len(password) < 8:
        parser.error("La contraseña debe tener al menos 8 caracteres")

    db = SessionLocal()
    try:
        existente = (
            db.query(Usuario).filter(Usuario.email == args.email.lower()).first()
        )
        if existente is not None:
            print(f"Ya existe un usuario con el correo {args.email}; no se creó otro.")
            return

        admin = Usuario(
            nombre_completo=args.nombre,
            email=args.email.lower(),
            contrasena_hash=hash_password(password),
            rol=RolUsuario.ADMIN.value,
            estado=EstadoUsuario.ACTIVO.value,
        )
        db.add(admin)
        db.commit()
        print(f"Administrador creado: {args.email}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
