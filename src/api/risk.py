from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.api.crud_utils import require_db
from src.db.database import get_db
from src.services.risk_score_service import get_claim_risk


router = APIRouter(tags=["Risk Score"])


@router.get("/claims/{claim_id}/risk")
def obtener_riesgo_siniestro(claim_id: str, db: Session | None = Depends(get_db)):
    db = require_db(db)
    result = get_claim_risk(db, claim_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Siniestro no encontrado.")
    return result
