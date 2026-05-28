from __future__ import annotations

from sqlalchemy.orm import Session
from collections import Counter, defaultdict

from src.entities.models import Asegurado, Documento, Poliza, Proveedor, Siniestro
from src.services.anomaly_service import anomaly_scores
from src.services.graph_service import graph_risk_scores
from src.services.nlp_service import calculate_text_similarity
from src.services.rules_service import evaluate_claim_rules, rules_score


def risk_level(score: float) -> str:
    if score >= 76:
        return "Rojo"
    if score >= 41:
        return "Amarillo"
    return "Verde"


def action_for_level(level: str) -> str:
    if level == "Rojo":
        return "Priorizar revision humana especializada antes de tomar decisiones operativas."
    if level == "Amarillo":
        return "Solicitar validacion documental y revisar relaciones del caso."
    return "Continuar flujo operativo normal con monitoreo."


def get_claim_risk(db: Session, claim_id: str) -> dict | None:
    claim = db.get(Siniestro, claim_id)
    if claim is None:
        return None

    all_claims = db.query(Siniestro).all()
    policies = db.query(Poliza).all()
    providers = db.query(Proveedor).all()
    policy = db.get(Poliza, claim.id_poliza) if claim.id_poliza else None
    provider = db.get(Proveedor, claim.id_proveedor) if claim.id_proveedor else None
    insured = db.get(Asegurado, claim.id_asegurado) if claim.id_asegurado else None
    documents = db.query(Documento).filter(Documento.id_siniestro == claim.id_siniestro).all()

    text_result = calculate_text_similarity(
        claim.descripcion,
        [item.descripcion for item in all_claims if item.id_siniestro != claim.id_siniestro],
    )
    triggered_rules = evaluate_claim_rules(
        claim,
        provider=provider,
        insured=insured,
        documents=documents,
        text_similarity=text_result["max_similarity"],
        policy=policy,
    )

    anomaly_result = anomaly_scores(all_claims, {item.id_poliza: item for item in policies})
    graph_result = graph_risk_scores(all_claims, {item.id_proveedor: item for item in providers})

    rules_partial = rules_score(triggered_rules)
    anomaly_partial = anomaly_result["scores_by_claim"].get(claim.id_siniestro, {}).get("anomaly_score", 0)
    text_partial = text_result["text_risk_score"]
    graph_partial = graph_result["scores_by_claim"].get(claim.id_siniestro, 0)

    final_score = round(
        min(
            100,
            (0.40 * rules_partial)
            + (0.25 * anomaly_partial)
            + (0.15 * text_partial)
            + (0.20 * graph_partial),
        ),
        2,
    )
    level = risk_level(final_score)

    explanation = (
        f"Score hibrido calculado con reglas ({rules_partial}), anomalias ({anomaly_partial}), "
        f"NLP ({text_partial}) y grafos ({graph_partial}). "
        "El resultado es una alerta de posible fraude para revision humana, no una acusacion."
    )

    claim.score_riesgo = final_score
    claim.estado_riesgo = level
    db.commit()

    return {
        "id_siniestro": claim.id_siniestro,
        "risk_score": final_score,
        "risk_level": level,
        "action_suggested": action_for_level(level),
        "rules_score": round(rules_partial, 2),
        "anomaly_score": anomaly_partial,
        "text_risk_score": text_partial,
        "graph_risk_score": graph_partial,
        "rules_triggered": triggered_rules,
        "text_similarity": text_result["max_similarity"],
        "matched_text": text_result["matched_text"],
        "graph_findings": graph_result["findings_by_claim"].get(claim.id_siniestro, []),
        "explanation": explanation,
    }


def ensure_bulk_risk_scores(db: Session) -> None:
    claims = db.query(Siniestro).all()
    if not claims:
        return
    if all(claim.score_riesgo is not None and claim.estado_riesgo for claim in claims):
        return

    policies = {item.id_poliza: item for item in db.query(Poliza).all()}
    providers = {item.id_proveedor: item for item in db.query(Proveedor).all()}
    insureds = {item.id_asegurado: item for item in db.query(Asegurado).all()}
    docs_by_claim = defaultdict(list)
    for doc in db.query(Documento).all():
        docs_by_claim[doc.id_siniestro].append(doc)

    descriptions = Counter(claim.descripcion for claim in claims if claim.descripcion)
    anomaly_result = anomaly_scores(claims, policies)
    graph_result = graph_risk_scores(claims, providers)

    for claim in claims:
        text_similarity = 1.0 if descriptions.get(claim.descripcion, 0) > 1 else 0.0
        triggered_rules = evaluate_claim_rules(
            claim,
            provider=providers.get(claim.id_proveedor),
            insured=insureds.get(claim.id_asegurado),
            documents=docs_by_claim.get(claim.id_siniestro, []),
            text_similarity=text_similarity,
            policy=policies.get(claim.id_poliza),
        )
        rules_partial = rules_score(triggered_rules)
        anomaly_partial = anomaly_result["scores_by_claim"].get(claim.id_siniestro, {}).get("anomaly_score", 0)
        text_partial = 100 if text_similarity >= 0.85 else 0
        graph_partial = graph_result["scores_by_claim"].get(claim.id_siniestro, 0)
        final_score = round(
            min(
                100,
                (0.40 * rules_partial)
                + (0.25 * anomaly_partial)
                + (0.15 * text_partial)
                + (0.20 * graph_partial),
            ),
            2,
        )
        claim.score_riesgo = final_score
        claim.estado_riesgo = risk_level(final_score)

    db.commit()
