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
from src.entities.models import Vehiculo
from src.schemas.models import VehiculoCreate, VehiculoOut, VehiculoUpdate


router = APIRouter(prefix="/api/vehiculos", tags=["Vehiculos"])


@router.get("", response_model=list[VehiculoOut])
def listar_vehiculos(
    skip: int = 0,
    limit: int = 100,
    db: Session | None = Depends(get_db),
):
    return list_records(db, Vehiculo, skip, limit)


@router.get("/{id_vehiculo}", response_model=VehiculoOut)
def obtener_vehiculo(id_vehiculo: str, db: Session | None = Depends(get_db)):
    return get_record(db, Vehiculo, "id_vehiculo", id_vehiculo)


@router.post("", response_model=VehiculoOut, status_code=201)
def crear_vehiculo(payload: VehiculoCreate, db: Session | None = Depends(get_db)):
    return create_record(db, Vehiculo, "id_vehiculo", payload)


@router.put("/{id_vehiculo}", response_model=VehiculoOut)
def actualizar_vehiculo(
    id_vehiculo: str,
    payload: VehiculoUpdate,
    db: Session | None = Depends(get_db),
):
    return update_record(db, Vehiculo, "id_vehiculo", id_vehiculo, payload)


@router.delete("/{id_vehiculo}")
def eliminar_vehiculo(id_vehiculo: str, db: Session | None = Depends(get_db)):
    return delete_record(db, Vehiculo, "id_vehiculo", id_vehiculo)
