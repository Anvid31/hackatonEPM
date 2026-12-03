"""Configuración del motor SQLAlchemy (SQLite local por defecto, escalable vía DATABASE_URL)."""
from __future__ import annotations

from pathlib import Path
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    """Base declarativa para todos los modelos ORM."""


def create_db_engine(database_url: str) -> Engine:
    """Crea el motor SQLAlchemy asegurando el directorio padre si es SQLite local."""
    connect_args: dict = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        if database_url != "sqlite:///:memory:":
            raw_path = database_url.replace("sqlite:///", "", 1)
            Path(raw_path).parent.mkdir(parents=True, exist_ok=True)
    return create_engine(database_url, connect_args=connect_args, future=True)


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Crea una fábrica de sesiones SQLAlchemy."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_db(engine: Engine) -> None:
    """Crea todas las tablas definidas en Base.metadata si no existen."""
    # Importar modelos para registrar tablas en metadata
    from epm_ice.infrastructure import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
