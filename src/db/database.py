import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker


load_dotenv()


def _get_database_url():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "DATABASE_URL no esta configurada. Copia .env.example a .env y pega tu URL de Neon."
        )

    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg://", 1)

    return database_url


DATABASE_URL = _get_database_url()
DATABASE_URL_IS_EXAMPLE = "usuario:password@host.neon.tech/nombre_db" in DATABASE_URL

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()


def get_db():
    if DATABASE_URL_IS_EXAMPLE:
        yield None
        return

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_db_tables():
    from src.entities import models  # noqa: F401

    if DATABASE_URL_IS_EXAMPLE:
        print("DATABASE_URL usa valores de ejemplo. Pega tu URL real de Neon en .env.")
        return

    Base.metadata.create_all(bind=engine)
