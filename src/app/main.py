from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src.features.nlp_engine import calcular_similitud_textual
from src.models.ml_engine import calcular_score_anomalia
from src.rules.rule_engine import evaluar_reglas_negocio


load_dotenv()

app = FastAPI(title="API Antifraude - Aseguradora del Sur")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SiniestroInput(BaseModel):
    id_siniestro: str
    descripcion: str
    monto_reclamado: float
    dias_poliza: int
    id_poliza: str | None = None
    id_asegurado: str | None = None
    ramo: str | None = None
    cobertura: str | None = None
    monto_estimado: float | None = None
    monto_pagado: float | None = None
    sucursal: str | None = None
    documentos_completos: bool = True
    documentos_inconsistentes: bool = False
    beneficiario: str | None = None
    dias_desde_inicio_poliza: int | None = None
    dias_desde_fin_poliza: int | None = None
    dias_entre_ocurrencia_reporte: int = 0
    historial_siniestros_asegurado: int = 0
    proveedor_recurrente: bool = False
    en_lista_restrictiva: bool = False
    tercero_identificado: bool = True
    suma_asegurada: float | None = None


@app.get("/")
async def health_check():
    return {"status": "ok", "servicio": "API Antifraude"}


@app.post("/api/procesar-siniestro")
async def procesar_siniestro(siniestro: SiniestroInput):
    historico_falso = [
        "Accidente en la via a la costa con fuga",
        "Me chocaron por detras y el otro conductor huyo",
        "Impacto lateral en interseccion con danos leves",
        "Robo de accesorios durante la noche",
    ]
    similitud = calcular_similitud_textual(siniestro.descripcion, historico_falso)

    datos_ml = {
        "monto_reclamado": siniestro.monto_reclamado,
        "dias_poliza": siniestro.dias_poliza,
    }
    score_ml = calcular_score_anomalia(datos_ml)
    resultado_reglas = evaluar_reglas_negocio(siniestro.model_dump())

    score_final = max(score_ml, resultado_reglas["puntos"])
    if similitud > 85:
        score_final = max(score_final, 90)
        resultado_reglas["alertas"].append(
            {
                "codigo": "RF-07",
                "nivel": "Amarillo",
                "motivo": "Narrativa clonada con similitud textual superior al 85%.",
            }
        )
    elif similitud > 55:
        score_final = max(score_final, 55)
        resultado_reglas["alertas"].append(
            {
                "codigo": "NLP-01",
                "nivel": "Amarillo",
                "motivo": "Narrativa similar a reclamos historicos.",
            }
        )

    estado = (
        "Rojo"
        if score_final >= 76
        else "Amarillo"
        if score_final >= 41
        else "Verde"
    )

    return {
        "id_siniestro": siniestro.id_siniestro,
        "score_riesgo": score_final,
        "estado": estado,
        "alerta_nlp": f"Similitud textual del {similitud}% detectada.",
        "alertas": resultado_reglas["alertas"],
        "recomendacion": "Priorizar revision humana especializada."
        if estado == "Rojo"
        else "Solicitar validacion documental adicional."
        if estado == "Amarillo"
        else "Continuar flujo operativo normal.",
        "resumen_ia": "Texto generado por IA: Todo ok",
    }
