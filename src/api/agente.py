from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.api.crud_utils import require_db
from src.db.database import get_db
from src.entities.models import Siniestro
from src.schemas.models import AgentePregunta, AgenteRespuesta


router = APIRouter(prefix="/api/agente", tags=["Agente IA"])


@router.post("/consultar", response_model=AgenteRespuesta)
def consultar_agente(
    payload: AgentePregunta,
    db: Session | None = Depends(get_db),
):
    db = require_db(db)
    pregunta = payload.pregunta.lower()

    total = db.query(func.count(Siniestro.id_siniestro)).scalar() or 0
    conteo_por_riesgo = dict(
        db.query(Siniestro.estado_riesgo, func.count(Siniestro.id_siniestro))
        .group_by(Siniestro.estado_riesgo)
        .all()
    )
    casos_rojos = (
        db.query(Siniestro)
        .filter(Siniestro.estado_riesgo == "Rojo")
        .order_by(Siniestro.score_riesgo.desc().nullslast())
        .limit(5)
        .all()
    )

    if "rojo" in pregunta or "riesgo" in pregunta or "prioridad" in pregunta:
        ids = [caso.id_siniestro for caso in casos_rojos]
        respuesta = (
            f"Hay {conteo_por_riesgo.get('Rojo', 0)} casos en rojo de {total} siniestros. "
            f"Los casos prioritarios son: {', '.join(ids) if ids else 'ninguno'}."
        )
    elif "amarillo" in pregunta:
        respuesta = (
            f"Hay {conteo_por_riesgo.get('Amarillo', 0)} casos amarillos. "
            "Conviene pedir validacion documental adicional antes de escalar."
        )
    elif "verde" in pregunta:
        respuesta = (
            f"Hay {conteo_por_riesgo.get('Verde', 0)} casos verdes. "
            "Estos pueden continuar el flujo operativo normal."
        )
    else:
        respuesta = (
            f"Actualmente hay {total} siniestros registrados. "
            f"Distribucion: Verde={conteo_por_riesgo.get('Verde', 0)}, "
            f"Amarillo={conteo_por_riesgo.get('Amarillo', 0)}, "
            f"Rojo={conteo_por_riesgo.get('Rojo', 0)}."
        )

    return {
        "respuesta": respuesta,
        "fuente": "Consulta sobre base de datos y reglas del prototipo. LLM pendiente.",
        "datos": {
            "total_siniestros": total,
            "conteo_por_riesgo": conteo_por_riesgo,
            "casos_rojos_prioritarios": [
                {
                    "id_siniestro": caso.id_siniestro,
                    "score_riesgo": caso.score_riesgo,
                    "descripcion": caso.descripcion,
                }
                for caso in casos_rojos
            ],
        },
    }
