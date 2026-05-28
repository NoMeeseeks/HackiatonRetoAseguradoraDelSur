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
from src.entities.models import Poliza
from src.schemas.models import PolizaCreate, PolizaOut, PolizaUpdate


router = APIRouter(prefix="/api/polizas", tags=["Polizas"])


@router.get("", response_model=list[PolizaOut])
def listar_polizas(skip: int = 0, limit: int = 100, db: Session | None = Depends(get_db)):
    return list_records(db, Poliza, skip, limit)


@router.get("/{id_poliza}", response_model=PolizaOut)
def obtener_poliza(id_poliza: str, db: Session | None = Depends(get_db)):
    return get_record(db, Poliza, "id_poliza", id_poliza)


@router.post("", response_model=PolizaOut, status_code=201)
def crear_poliza(payload: PolizaCreate, db: Session | None = Depends(get_db)):
    return create_record(db, Poliza, "id_poliza", payload)


@router.put("/{id_poliza}", response_model=PolizaOut)
def actualizar_poliza(
    id_poliza: str,
    payload: PolizaUpdate,
    db: Session | None = Depends(get_db),
):
    return update_record(db, Poliza, "id_poliza", id_poliza, payload)


@router.delete("/{id_poliza}")
def eliminar_poliza(id_poliza: str, db: Session | None = Depends(get_db)):
    return delete_record(db, Poliza, "id_poliza", id_poliza)
