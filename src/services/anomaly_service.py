from __future__ import annotations

import pandas as pd
from sklearn.ensemble import IsolationForest


FEATURES = [
    "monto_reclamado",
    "dias_entre_ocurrencia_reporte",
    "historial_siniestros_aseg",
    "historial_siniestros_veh",
    "monto_vs_suma_asegurada",
    "frecuencia_proveedor",
    "frecuencia_conductor",
]


def _claim_rows(claims, policies_by_id=None, provider_counts=None, conductor_counts=None):
    policies_by_id = policies_by_id or {}
    provider_counts = provider_counts or {}
    conductor_counts = conductor_counts or {}
    rows = []
    claim_ids = []

    for claim in claims:
        policy = policies_by_id.get(claim.id_poliza)
        suma = policy.suma_asegurada if policy else None
        monto_vs_suma = claim.monto_reclamado / suma if suma else 0
        rows.append(
            {
                "monto_reclamado": claim.monto_reclamado or 0,
                "dias_entre_ocurrencia_reporte": claim.dias_entre_ocurrencia_reporte or 0,
                "historial_siniestros_aseg": claim.historial_siniestros_aseg or 0,
                "historial_siniestros_veh": claim.historial_siniestros_veh or 0,
                "monto_vs_suma_asegurada": monto_vs_suma,
                "frecuencia_proveedor": provider_counts.get(claim.id_proveedor, 0),
                "frecuencia_conductor": conductor_counts.get(claim.id_conductor, 0),
            }
        )
        claim_ids.append(claim.id_siniestro)

    return claim_ids, pd.DataFrame(rows, columns=FEATURES)


def anomaly_scores(claims, policies_by_id=None) -> dict:
    if not claims:
        return {"scores_by_claim": {}, "ranking": [], "porcentaje_anomalias": 0.0}

    provider_counts = {}
    conductor_counts = {}
    for claim in claims:
        provider_counts[claim.id_proveedor] = provider_counts.get(claim.id_proveedor, 0) + 1
        conductor_counts[claim.id_conductor] = conductor_counts.get(claim.id_conductor, 0) + 1

    claim_ids, frame = _claim_rows(claims, policies_by_id, provider_counts, conductor_counts)
    contamination = min(max(0.05, 20 / max(len(frame), 1)), 0.25)
    model = IsolationForest(contamination=contamination, random_state=42)
    predictions = model.fit_predict(frame)
    raw_scores = -model.decision_function(frame)
    min_score = float(raw_scores.min())
    max_score = float(raw_scores.max())

    scores_by_claim = {}
    ranking = []
    for claim_id, pred, raw in zip(claim_ids, predictions, raw_scores):
        normalized = 0.0 if max_score == min_score else (float(raw) - min_score) / (max_score - min_score)
        anomaly_score = round(normalized * 100, 2)
        is_anomaly = bool(pred == -1)
        scores_by_claim[claim_id] = {
            "anomaly_score": anomaly_score,
            "is_anomaly": is_anomaly,
            "rareza": round(float(raw), 4),
        }
        ranking.append({"id_siniestro": claim_id, **scores_by_claim[claim_id]})

    ranking.sort(key=lambda item: item["anomaly_score"], reverse=True)
    anomaly_count = sum(1 for item in ranking if item["is_anomaly"])

    return {
        "scores_by_claim": scores_by_claim,
        "ranking": ranking,
        "porcentaje_anomalias": round((anomaly_count / len(claims)) * 100, 2),
    }
