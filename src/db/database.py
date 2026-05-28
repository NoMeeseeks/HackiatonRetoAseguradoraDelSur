import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.schema import CreateColumn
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
    sync_known_type_changes()
    sync_missing_columns()


def sync_known_type_changes():
    statements = [
        """
        ALTER TABLE siniestros
        ALTER COLUMN documentos_completos DROP NOT NULL
        """,
        """
        ALTER TABLE documentos
        ALTER COLUMN entregado TYPE VARCHAR(20)
        USING CASE
            WHEN entregado IS NULL THEN NULL
            WHEN entregado::text IN ('true', 't', '1') THEN 'true'
            WHEN entregado::text IN ('false', 'f', '0') THEN 'false'
            ELSE entregado::text
        END
        """,
        """
        ALTER TABLE documentos
        ALTER COLUMN legible TYPE VARCHAR(20)
        USING CASE
            WHEN legible IS NULL THEN NULL
            WHEN legible::text IN ('true', 't', '1') THEN 'true'
            WHEN legible::text IN ('false', 'f', '0') THEN 'false'
            ELSE legible::text
        END
        """,
        """
        ALTER TABLE documentos
        ALTER COLUMN inconsistencia_detectada TYPE VARCHAR(20)
        USING CASE
            WHEN inconsistencia_detectada IS NULL THEN NULL
            WHEN inconsistencia_detectada::text IN ('true', 't', '1') THEN 'true'
            WHEN inconsistencia_detectada::text IN ('false', 'f', '0') THEN 'false'
            ELSE inconsistencia_detectada::text
        END
        """,
    ]

    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))


def sync_missing_columns():
    inspector = inspect(engine)
    dialect = engine.dialect

    with engine.begin() as connection:
        for table in Base.metadata.sorted_tables:
            existing_columns = {
                column["name"] for column in inspector.get_columns(table.name)
            }

            for column in table.columns:
                if column.name in existing_columns:
                    continue

                column_sql = str(CreateColumn(column).compile(dialect=dialect))
                # Las columnas nuevas se agregan sin constraints fuertes para no romper datos existentes.
                column_sql = column_sql.replace(" NOT NULL", "")
                column_sql = column_sql.replace(" PRIMARY KEY", "")
                connection.execute(
                    text(f'ALTER TABLE "{table.name}" ADD COLUMN IF NOT EXISTS {column_sql}')
                )
