from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.api.crud_utils import (
    create_record,
    delete_record,
    get_record,
    list_records,
    update_record,
)
from src.db.database import get_db
from src.entities.models import Asegurado
from src.schemas.models import AseguradoCreate, AseguradoOut, AseguradoUpdate


router = APIRouter(prefix="/api/asegurados", tags=["Asegurados"])


@router.get("", response_model=list[AseguradoOut])
def listar_asegurados(
    skip: int = 0,
    limit: int = 100,
    db: Session | None = Depends(get_db),
):
    return list_records(db, Asegurado, skip, limit)


@router.get("/{id_asegurado}", response_model=AseguradoOut)
def obtener_asegurado(id_asegurado: str, db: Session | None = Depends(get_db)):
    return get_record(db, Asegurado, "id_asegurado", id_asegurado)


@router.post("", response_model=AseguradoOut, status_code=201)
def crear_asegurado(payload: AseguradoCreate, db: Session | None = Depends(get_db)):
    return create_record(db, Asegurado, "id_asegurado", payload)


@router.put("/{id_asegurado}", response_model=AseguradoOut)
def actualizar_asegurado(
    id_asegurado: str,
    payload: AseguradoUpdate,
    db: Session | None = Depends(get_db),
):
    return update_record(db, Asegurado, "id_asegurado", id_asegurado, payload)


@router.delete("/{id_asegurado}")
def eliminar_asegurado(id_asegurado: str, db: Session | None = Depends(get_db)):
    return delete_record(db, Asegurado, "id_asegurado", id_asegurado)
