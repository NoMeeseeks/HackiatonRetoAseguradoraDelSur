from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd
from sqlalchemy.dialects.postgresql import insert

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from src.db.database import SessionLocal, create_db_tables
from src.entities.models import Asegurado, Documento, Poliza, Proveedor, Siniestro, Vehiculo


BASE_DIR = Path("C:/Users/xavie/Downloads")

FILES = {
    Asegurado: BASE_DIR / "01_asegurados.csv",
    Proveedor: BASE_DIR / "02_proveedores.csv",
    Poliza: BASE_DIR / "03_polizas.csv",
    Vehiculo: BASE_DIR / "04_vehiculos.csv",
    Siniestro: BASE_DIR / "05_siniestros.csv",
    Documento: BASE_DIR / "06_documentos.csv",
}

DATE_COLUMNS = {
    Poliza: ["fecha_inicio", "fecha_fin"],
    Siniestro: ["fecha_ocurrencia", "fecha_reporte"],
    Documento: ["fecha_emision"],
}

BOOL_INT_COLUMNS = {
    Asegurado: ["mora_actual", "lista_restrictiva"],
    Proveedor: ["lista_restrictiva"],
}


def clean_value(value):
    if pd.isna(value):
        return None
    return value


def load_model(db, model, path: Path):
    print(f"Cargando {path.name} -> {model.__tablename__}")
    frame = pd.read_csv(path, encoding="utf-8")
    for column in DATE_COLUMNS.get(model, []):
        frame[column] = pd.to_datetime(frame[column], errors="coerce").dt.date
    for column in BOOL_INT_COLUMNS.get(model, []):
        frame[column] = frame[column].fillna(0).astype(int).astype(bool)

    allowed_columns = {column.name for column in model.__table__.columns}
    rows = [
        {key: clean_value(value) for key, value in row.items() if key in allowed_columns}
        for row in frame.to_dict(orient="records")
    ]
    primary_key = next(column.name for column in model.__table__.primary_key.columns)
    update_columns = {
        column.name: getattr(insert(model).excluded, column.name)
        for column in model.__table__.columns
        if column.name != primary_key
    }

    for index in range(0, len(rows), 500):
        batch = rows[index : index + 500]
        statement = insert(model).values(batch)
        statement = statement.on_conflict_do_update(
            index_elements=[primary_key],
            set_=update_columns,
        )
        db.execute(statement)
        db.commit()

    return len(rows)


def main():
    create_db_tables()
    db = SessionLocal()
    try:
        for model, path in FILES.items():
            count = load_model(db, model, path)
            print(f"{model.__tablename__}: {count} registros cargados")
    finally:
        db.close()


if __name__ == "__main__":
    main()
