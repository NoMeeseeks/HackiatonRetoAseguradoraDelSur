from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.api.crud_utils import require_db
from src.db.database import get_db
from src.entities.models import Asegurado, Poliza, Proveedor, Siniestro
from src.services.risk_score_service import ensure_bulk_risk_scores


router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def dashboard_summary(db: Session | None = Depends(get_db)):
    db = require_db(db)
    ensure_bulk_risk_scores(db)
    claims = db.query(Siniestro).all()

    total = len(claims)
    rojos = sum(1 for claim in claims if claim.estado_riesgo == "Rojo")
    amarillos = sum(1 for claim in claims if claim.estado_riesgo == "Amarillo")
    verdes = sum(1 for claim in claims if claim.estado_riesgo == "Verde")
    sospechosos = rojos + amarillos
    monto_total = sum(claim.monto_reclamado or 0 for claim in claims)
    monto_sospechoso = sum(
        claim.monto_reclamado or 0
        for claim in claims
        if claim.estado_riesgo in {"Rojo", "Amarillo"}
    )

    top_proveedores = (
        db.query(Siniestro.id_proveedor, func.count(Siniestro.id_siniestro), func.sum(Siniestro.monto_reclamado))
        .filter(Siniestro.estado_riesgo.in_(["Rojo", "Amarillo"]))
        .group_by(Siniestro.id_proveedor)
        .order_by(func.count(Siniestro.id_siniestro).desc())
        .limit(10)
        .all()
    )
    top_asegurados = (
        db.query(Siniestro.id_asegurado, func.count(Siniestro.id_siniestro))
        .group_by(Siniestro.id_asegurado)
        .order_by(func.count(Siniestro.id_siniestro).desc())
        .limit(10)
        .all()
    )
    fraude_dist = (
        db.query(Siniestro.tipo_fraude_inyectado, func.count(Siniestro.id_siniestro))
        .group_by(Siniestro.tipo_fraude_inyectado)
        .all()
    )
    ciudad_dist = (
        db.query(Poliza.ciudad, func.count(Siniestro.id_siniestro))
        .join(Poliza, Poliza.id_poliza == Siniestro.id_poliza, isouter=True)
        .group_by(Poliza.ciudad)
        .all()
    )
    prioritarios = (
        db.query(Siniestro)
        .order_by(Siniestro.score_riesgo.desc().nullslast())
        .limit(15)
        .all()
    )

    return {
        "total_siniestros": total,
        "total_alertas_rojas": rojos,
        "total_alertas_amarillas": amarillos,
        "total_alertas_verdes": verdes,
        "porcentaje_sospechoso": round((sospechosos / total) * 100, 2) if total else 0,
        "monto_reclamado_total": round(monto_total, 2),
        "monto_reclamado_sospechoso": round(monto_sospechoso, 2),
        "top_proveedores_alertados": [
            {"id_proveedor": row[0], "total_alertas": row[1], "monto_reclamado": float(row[2] or 0)}
            for row in top_proveedores
        ],
        "top_asegurados_frecuencia": [
            {"id_asegurado": row[0], "total_siniestros": row[1]} for row in top_asegurados
        ],
        "distribucion_por_tipo_fraude": [
            {"tipo_fraude": row[0] or "sin_etiqueta", "total": row[1]} for row in fraude_dist
        ],
        "distribucion_por_ciudad": [
            {"ciudad": row[0] or "sin_ciudad", "total": row[1]} for row in ciudad_dist
        ],
        "casos_prioritarios": [
            {
                "id_siniestro": claim.id_siniestro,
                "risk_score": claim.score_riesgo,
                "risk_level": claim.estado_riesgo,
                "monto_reclamado": claim.monto_reclamado,
                "id_proveedor": claim.id_proveedor,
                "id_asegurado": claim.id_asegurado,
            }
            for claim in prioritarios
        ],
    }
