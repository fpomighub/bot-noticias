"""
Gestión de conexión a base de datos y sesiones SQLAlchemy
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
from loguru import logger

from config.settings import DATABASE_URL, DATA_DIR
from src.database.models import Base


# Crear directorio data/ si no existe (necesario para SQLite)
DATA_DIR.mkdir(exist_ok=True)

# Motor de base de datos
_connect_args = {"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
engine = create_engine(
    DATABASE_URL,
    connect_args=_connect_args,
    echo=False,  # poner True para ver queries SQL en debug
)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def init_db() -> None:
    """Crea todas las tablas si no existen"""
    Base.metadata.create_all(bind=engine)
    logger.info(f"Base de datos inicializada: {DATABASE_URL}")


@contextmanager
def get_session() -> Session:
    """Context manager para obtener una sesión con commit/rollback automático"""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error(f"Error en sesión DB: {e}")
        raise
    finally:
        session.close()
