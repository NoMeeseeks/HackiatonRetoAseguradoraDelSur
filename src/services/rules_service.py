from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass
class RuleResult:
    code: str
    name: str
    points: float
    severity: str
    explanation: str


def _is_yes(value) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in {"si", "sí", "true", "1", "yes", "y"}


def _contains(value, *needles: str) -> bool:
    text = (value or "").lower()
    return all(needle.lower() in text for needle in needles)


def evaluate_claim_rules(claim, provider=None, insured=None, documents=None, text_similarity=0.0, policy=None):
    documents = documents or []
    triggered: list[RuleResult] = []

    cobertura = claim.cobertura or ""
    tipo_fraude = (claim.tipo_fraude_inyectado or "").lower()

    if _contains(cobertura, "robo") and (
        _contains(cobertura, "total") or "ptxrb" in cobertura.lower()
    ):
        triggered.append(
            RuleResult(
                "RF-01",
                "Cobertura perdida total por robo",
                18,
                "Rojo",
                "Cobertura de robo total requiere revision prioritaria por su severidad.",
            )
        )

    inconsistent_docs = [
        doc
        for doc in documents
        if _is_yes(doc.inconsistencia_detectada) or not _is_yes(doc.legible)
    ]
    missing_docs = [doc for doc in documents if not _is_yes(doc.entregado)]
    if inconsistent_docs:
        triggered.append(
            RuleResult(
                "RF-02",
                "Documentos inconsistentes o ilegibles",
                18,
                "Rojo",
                f"Se detectaron {len(inconsistent_docs)} documentos inconsistentes o ilegibles.",
            )
        )

    if (provider and provider.lista_restrictiva) or (insured and insured.lista_restrictiva):
        triggered.append(
            RuleResult(
                "RF-03",
                "Coincidencia con lista restrictiva",
                20,
                "Rojo",
                "Asegurado o proveedor aparece en lista restrictiva simulada.",
            )
        )

    if "dinamica_imposible" in tipo_fraude or "fisicamente" in tipo_fraude:
        triggered.append(
            RuleResult(
                "RF-04",
                "Dinamica del accidente fisicamente improbable",
                16,
                "Rojo",
                "El tipo de fraude inyectado sugiere dinamica fisicamente improbable.",
            )
        )

    dias_borde = min(
        [
            value
            for value in [
                claim.dias_desde_inicio_poliza,
                claim.dias_desde_fin_poliza,
            ]
            if value is not None
        ],
        default=None,
    )
    if dias_borde is not None:
        if dias_borde <= 2:
            triggered.append(
                RuleResult(
                    "RF-05",
                    "Siniestro extremo al borde de vigencia",
                    12,
                    "Amarillo",
                    "El siniestro ocurrio dentro de las primeras/ultimas 48 horas de vigencia.",
                )
            )
        elif dias_borde <= 30:
            triggered.append(
                RuleResult(
                    "SIG-01",
                    "Reclamo cercano al borde de vigencia",
                    6,
                    "Amarillo",
                    "El siniestro ocurrio a 30 dias o menos del inicio/fin de vigencia.",
                )
            )

    if _contains(cobertura, "robo") and (claim.dias_entre_ocurrencia_reporte or 0) > 4:
        triggered.append(
            RuleResult(
                "RF-06",
                "Demora atipica en denuncia de robo",
                10,
                "Amarillo",
                "El reclamo de robo fue reportado con demora mayor a 4 dias.",
            )
        )
    elif (claim.dias_entre_ocurrencia_reporte or 0) > 7:
        triggered.append(
            RuleResult(
                "SIG-02",
                "Reporte tardio del siniestro",
                5,
                "Amarillo",
                "El siniestro fue reportado despues de mas de 7 dias.",
            )
        )

    if text_similarity >= 0.85:
        triggered.append(
            RuleResult(
                "RF-07",
                "Narrativa clonada",
                10,
                "Amarillo",
                f"La descripcion tiene {round(text_similarity * 100, 2)}% de similitud con otro reclamo.",
            )
        )
    elif text_similarity >= 0.70:
        triggered.append(
            RuleResult(
                "SIG-03",
                "Narrativa similar",
                5,
                "Amarillo",
                f"La descripcion tiene {round(text_similarity * 100, 2)}% de similitud textual.",
            )
        )

    if (claim.historial_siniestros_aseg or 0) >= 3:
        triggered.append(
            RuleResult(
                "SIG-04",
                "Alta frecuencia de reclamos por asegurado",
                8,
                "Amarillo",
                "El asegurado registra 3 o mas siniestros historicos.",
            )
        )

    if (claim.historial_siniestros_veh or 0) >= 3:
        triggered.append(
            RuleResult(
                "SIG-05",
                "Alta frecuencia de reclamos por vehiculo",
                6,
                "Amarillo",
                "El vehiculo registra 3 o mas siniestros historicos.",
            )
        )

    if provider and (provider.reclamos_asociados or 0) >= 50:
        triggered.append(
            RuleResult(
                "SIG-06",
                "Proveedor recurrente",
                8,
                "Amarillo",
                "El proveedor concentra un volumen alto de reclamos asociados.",
            )
        )

    if missing_docs:
        triggered.append(
            RuleResult(
                "SIG-07",
                "Documentos incompletos",
                4,
                "Amarillo",
                f"Faltan {len(missing_docs)} documentos requeridos o declarados.",
            )
        )

    if policy and policy.suma_asegurada and claim.monto_reclamado:
        ratio = claim.monto_reclamado / policy.suma_asegurada
        if ratio >= 0.95:
            triggered.append(
                RuleResult(
                    "SIG-08",
                    "Monto cercano a suma asegurada",
                    5,
                    "Amarillo",
                    f"El monto reclamado representa {round(ratio * 100, 2)}% de la suma asegurada.",
                )
            )

    return [asdict(item) for item in triggered]


def rules_score(rules: list[dict]) -> float:
    return min(sum(rule["points"] for rule in rules) * 2.5, 100)
