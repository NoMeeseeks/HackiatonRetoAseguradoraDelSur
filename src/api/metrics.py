from fastapi import APIRouter, Depends
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sqlalchemy.orm import Session

from src.api.crud_utils import require_db
from src.db.database import get_db
from src.entities.models import Poliza, Siniestro
from src.services.anomaly_service import anomaly_scores
from src.services.nlp_service import nlp_patterns
from src.services.risk_score_service import ensure_bulk_risk_scores


router = APIRouter(prefix="/metrics", tags=["Metrics"])


@router.get("/supervised")
def metricas_supervisadas(db: Session | None = Depends(get_db)):
    db = require_db(db)
    claims = db.query(Siniestro).all()
    if not claims:
        return {"precision": 0, "recall": 0, "f1_score": 0, "confusion_matrix": [[0, 0], [0, 0]], "auc_roc": None}

    ensure_bulk_risk_scores(db)
    claims = db.query(Siniestro).all()

    y_true = [int(claim.etiqueta_fraude_simulada or 0) for claim in claims]
    scores = [float(claim.score_riesgo or 0) for claim in claims]
    y_pred = [1 if score >= 76 else 0 for score in scores]

    auc = None
    if len(set(y_true)) > 1:
        auc = round(float(roc_auc_score(y_true, scores)), 4)

    return {
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
        "auc_roc": auc,
        "ground_truth": "etiqueta_fraude_simulada",
        "positive_prediction_rule": "risk_score >= 76",
    }


@router.get("/anomalies")
def metricas_anomalias(db: Session | None = Depends(get_db)):
    db = require_db(db)
    claims = db.query(Siniestro).all()
    policies = {policy.id_poliza: policy for policy in db.query(Poliza).all()}
    result = anomaly_scores(claims, policies)
    return {
        "porcentaje_anomalias": result["porcentaje_anomalias"],
        "ranking_anomalias": result["ranking"][:50],
        "score_de_rareza": "rareza calculada con Isolation Forest",
        "validacion_contra_reglas": "Comparar ranking contra /claims/{id}/risk rules_triggered.",
    }


@router.get("/nlp")
def metricas_nlp(db: Session | None = Depends(get_db)):
    db = require_db(db)
    claims = db.query(Siniestro).all()
    patterns = nlp_patterns(claims)
    return {
        "narrativas_repetidas": patterns["narrativas_repetidas"],
        "similitud_textual": "TF-IDF + cosine similarity",
        "reclamos_con_descripciones_clonadas": patterns["reclamos_con_descripciones_clonadas"],
        "resumen_patrones_textuales": {
            "total_descripciones_analizadas": patterns["total_descripciones_analizadas"],
            "total_pares_clonados_detectados": len(patterns["reclamos_con_descripciones_clonadas"]),
        },
    }
