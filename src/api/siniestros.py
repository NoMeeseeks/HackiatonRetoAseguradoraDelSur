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
from src.entities.models import Siniestro
from src.schemas.models import SiniestroCreate, SiniestroOut, SiniestroUpdate


router = APIRouter(prefix="/api/siniestros", tags=["Siniestros"])


@router.get("", response_model=list[SiniestroOut])
def listar_siniestros(
    skip: int = 0,
    limit: int = 100,
    db: Session | None = Depends(get_db),
):
    return list_records(db, Siniestro, skip, limit)


@router.get("/{id_siniestro}", response_model=SiniestroOut)
def obtener_siniestro(
    id_siniestro: str,
    db: Session | None = Depends(get_db),
):
    return get_record(db, Siniestro, "id_siniestro", id_siniestro)


@router.post("", response_model=SiniestroOut, status_code=201)
def crear_siniestro(
    payload: SiniestroCreate,
    db: Session | None = Depends(get_db),
):
    return create_record(db, Siniestro, "id_siniestro", payload)


@router.put("/{id_siniestro}", response_model=SiniestroOut)
def actualizar_siniestro(
    id_siniestro: str,
    payload: SiniestroUpdate,
    db: Session | None = Depends(get_db),
):
    return update_record(db, Siniestro, "id_siniestro", id_siniestro, payload)


@router.delete("/{id_siniestro}")
def eliminar_siniestro(
    id_siniestro: str,
    db: Session | None = Depends(get_db),
):
    return delete_record(db, Siniestro, "id_siniestro", id_siniestro)
