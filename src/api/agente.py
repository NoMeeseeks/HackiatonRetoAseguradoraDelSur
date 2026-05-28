from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.api.crud_utils import require_db
from src.db.database import get_db
from src.entities.models import Documento, Siniestro
from src.schemas.models import AgentePregunta, AgenteRespuesta
from src.services.llm_service import ask_openai_agent
from src.services.risk_score_service import get_claim_risk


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


router_v2 = APIRouter(prefix="/ai-agent", tags=["AI Agent"])


@router_v2.post("/query", response_model=AgenteRespuesta)
def ai_agent_query(
    payload: AgentePregunta,
    db: Session | None = Depends(get_db),
):
    db = require_db(db)
    pregunta = payload.pregunta.lower()

    llm_context = {}

    if "10" in pregunta and ("mayor riesgo" in pregunta or "alto riesgo" in pregunta):
        claims = (
            db.query(Siniestro)
            .order_by(Siniestro.score_riesgo.desc().nullslast())
            .limit(10)
            .all()
        )
        respuesta = "Estos son los 10 siniestros con mayor riesgo para revision del analista."
        datos = {
            "claims": [
                {
                    "id_siniestro": claim.id_siniestro,
                    "risk_score": claim.score_riesgo,
                    "risk_level": claim.estado_riesgo,
                    "monto_reclamado": claim.monto_reclamado,
                }
                for claim in claims
            ]
        }
        llm_context = {"intent": "top_risk_claims", **datos}
    elif "por que" in pregunta or "por qué" in pregunta:
        claim_id = next((token.upper() for token in pregunta.replace("?", "").split() if token.upper().startswith("SIN-")), None)
        if claim_id:
            risk = get_claim_risk(db, claim_id)
            respuesta = (
                f"El siniestro {claim_id} requiere revision por su combinacion de reglas, "
                "anomalias, similitud textual y relaciones. No es una acusacion de fraude."
            )
            datos = {"risk": risk}
            llm_context = {"intent": "explain_claim_risk", **datos}
        else:
            respuesta = "Indica el id del siniestro, por ejemplo: Por que SIN-00001 es alto riesgo?"
            datos = {}
            llm_context = {"intent": "missing_claim_id", "message": respuesta}
    elif "proveedores" in pregunta:
        rows = (
            db.query(Siniestro.id_proveedor, func.count(Siniestro.id_siniestro))
            .filter(Siniestro.estado_riesgo.in_(["Rojo", "Amarillo"]))
            .group_by(Siniestro.id_proveedor)
            .order_by(func.count(Siniestro.id_siniestro).desc())
            .limit(10)
            .all()
        )
        respuesta = "Estos proveedores concentran mas alertas para revision, sin implicar acusacion."
        datos = {"top_proveedores": [{"id_proveedor": row[0], "alertas": row[1]} for row in rows]}
        llm_context = {"intent": "top_alerted_providers", **datos}
    elif "documentos" in pregunta:
        docs = (
            db.query(Documento)
            .filter((Documento.entregado != "Si") | (Documento.legible != "Si") | (Documento.inconsistencia_detectada == "Si"))
            .limit(30)
            .all()
        )
        respuesta = "Estos documentos requieren revision en casos potencialmente criticos."
        datos = {
            "documentos": [
                {
                    "id_documento": doc.id_documento,
                    "id_siniestro": doc.id_siniestro,
                    "entregado": doc.entregado,
                    "legible": doc.legible,
                    "inconsistencia_detectada": doc.inconsistencia_detectada,
                }
                for doc in docs
            ]
        }
        llm_context = {"intent": "critical_documents", **datos}
    elif "resumen ejecutivo" in pregunta:
        total = db.query(func.count(Siniestro.id_siniestro)).scalar() or 0
        rojos = db.query(func.count(Siniestro.id_siniestro)).filter(Siniestro.estado_riesgo == "Rojo").scalar() or 0
        amarillos = db.query(func.count(Siniestro.id_siniestro)).filter(Siniestro.estado_riesgo == "Amarillo").scalar() or 0
        respuesta = (
            f"Resumen ejecutivo: existen {total} siniestros analizados, con {rojos} alertas rojas "
            f"y {amarillos} amarillas. Estos casos representan posibles riesgos y requieren revision humana."
        )
        datos = {"total_siniestros": total, "rojos": rojos, "amarillos": amarillos}
        llm_context = {"intent": "executive_summary", **datos}
    else:
        total = db.query(func.count(Siniestro.id_siniestro)).scalar() or 0
        respuesta = (
            f"Puedo ayudarte a revisar posibles fraudes, proveedores alertados, documentos faltantes "
            f"y casos prioritarios. Hay {total} siniestros disponibles."
        )
        datos = {"sugerencias": [
            "Cuales son los 10 siniestros con mayor riesgo?",
            "Por que SIN-00001 fue marcado como alto riesgo?",
            "Que proveedores concentran mas alertas?",
            "Que documentos faltan en casos criticos?",
            "Genera resumen ejecutivo de casos criticos.",
        ]}
        llm_context = {"intent": "general_help", **datos}

    llm = {"enabled": False, "model": None, "error": None}
    try:
        llm = ask_openai_agent(payload.pregunta, llm_context)
        if llm["answer"]:
            respuesta = llm["answer"]
    except Exception as exc:
        llm = {
            "enabled": False,
            "model": None,
            "error": f"No se pudo generar respuesta LLM: {exc.__class__.__name__}",
        }

    return {
        "respuesta": respuesta,
        "fuente": "OpenAI Responses API + base relacional + score hibrido."
        if llm["enabled"]
        else "Base relacional + score hibrido. Respuesta deterministica por fallback.",
        "datos": {**datos, "llm": llm},
    }
