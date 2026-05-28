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
from src.entities.models import Documento
from src.schemas.models import DocumentoCreate, DocumentoOut, DocumentoUpdate


router = APIRouter(prefix="/api/documentos", tags=["Documentos"])


@router.get("", response_model=list[DocumentoOut])
def listar_documentos(
    skip: int = 0,
    limit: int = 100,
    db: Session | None = Depends(get_db),
):
    return list_records(db, Documento, skip, limit)


@router.get("/{id_documento}", response_model=DocumentoOut)
def obtener_documento(id_documento: str, db: Session | None = Depends(get_db)):
    return get_record(db, Documento, "id_documento", id_documento)


@router.post("", response_model=DocumentoOut, status_code=201)
def crear_documento(payload: DocumentoCreate, db: Session | None = Depends(get_db)):
    return create_record(db, Documento, "id_documento", payload)


@router.put("/{id_documento}", response_model=DocumentoOut)
def actualizar_documento(
    id_documento: str,
    payload: DocumentoUpdate,
    db: Session | None = Depends(get_db),
):
    return update_record(db, Documento, "id_documento", id_documento, payload)


@router.delete("/{id_documento}")
def eliminar_documento(id_documento: str, db: Session | None = Depends(get_db)):
    return delete_record(db, Documento, "id_documento", id_documento)
