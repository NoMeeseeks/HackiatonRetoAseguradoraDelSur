from typing import Type

from fastapi import HTTPException, status
from sqlalchemy.orm import Session


def require_db(db: Session | None) -> Session:
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Base de datos no configurada. Revisa DATABASE_URL en .env.",
        )
    return db


def list_records(db: Session | None, model: Type, skip: int = 0, limit: int = 100):
    db = require_db(db)
    return db.query(model).offset(skip).limit(limit).all()


def get_record(db: Session | None, model: Type, pk_field: str, pk_value: str):
    db = require_db(db)
    record = db.get(model, pk_value)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe registro con {pk_field}={pk_value}.",
        )
    return record


def create_record(db: Session | None, model: Type, pk_field: str, payload):
    db = require_db(db)
    data = payload.model_dump()
    pk_value = data[pk_field]
    if db.get(model, pk_value) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe registro con {pk_field}={pk_value}.",
        )

    record = model(**data)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def update_record(db: Session | None, model: Type, pk_field: str, pk_value: str, payload):
    db = require_db(db)
    record = get_record(db, model, pk_field, pk_value)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(record, field, value)

    db.commit()
    db.refresh(record)
    return record


def delete_record(db: Session | None, model: Type, pk_field: str, pk_value: str):
    db = require_db(db)
    record = get_record(db, model, pk_field, pk_value)
    db.delete(record)
    db.commit()
    return {"mensaje": f"Registro {pk_field}={pk_value} eliminado."}
