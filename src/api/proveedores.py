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
from src.entities.models import Proveedor
from src.schemas.models import ProveedorCreate, ProveedorOut, ProveedorUpdate


router = APIRouter(prefix="/api/proveedores", tags=["Proveedores"])


@router.get("", response_model=list[ProveedorOut])
def listar_proveedores(
    skip: int = 0,
    limit: int = 100,
    db: Session | None = Depends(get_db),
):
    return list_records(db, Proveedor, skip, limit)


@router.get("/{id_proveedor}", response_model=ProveedorOut)
def obtener_proveedor(id_proveedor: str, db: Session | None = Depends(get_db)):
    return get_record(db, Proveedor, "id_proveedor", id_proveedor)


@router.post("", response_model=ProveedorOut, status_code=201)
def crear_proveedor(payload: ProveedorCreate, db: Session | None = Depends(get_db)):
    return create_record(db, Proveedor, "id_proveedor", payload)


@router.put("/{id_proveedor}", response_model=ProveedorOut)
def actualizar_proveedor(
    id_proveedor: str,
    payload: ProveedorUpdate,
    db: Session | None = Depends(get_db),
):
    return update_record(db, Proveedor, "id_proveedor", id_proveedor, payload)


@router.delete("/{id_proveedor}")
def eliminar_proveedor(id_proveedor: str, db: Session | None = Depends(get_db)):
    return delete_record(db, Proveedor, "id_proveedor", id_proveedor)
