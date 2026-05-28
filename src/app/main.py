from datetime import date

from dotenv import load_dotenv
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.api import (
    agente,
    asegurados,
    dashboard,
    documentos,
    metrics,
    polizas,
    proveedores,
    risk,
    siniestros,
    vehiculos,
)
from src.db.database import create_db_tables, get_db
from src.entities.models import Siniestro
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

app.include_router(siniestros.router)
app.include_router(polizas.router)
app.include_router(asegurados.router)
app.include_router(proveedores.router)
app.include_router(vehiculos.router)
app.include_router(documentos.router)
app.include_router(agente.router)
app.include_router(agente.router_v2)
app.include_router(risk.router)
app.include_router(metrics.router)
app.include_router(dashboard.router)


class SiniestroInput(BaseModel):
    id_siniestro: str
    descripcion: str
    monto_reclamado: float
    dias_poliza: int
    id_poliza: str | None = None
    id_asegurado: str | None = None
    id_vehiculo: str | None = None
    id_conductor: str | None = None
    id_proveedor: str | None = None
    ramo: str | None = None
    cobertura: str | None = None
    fecha_ocurrencia: date | None = None
    fecha_reporte: date | None = None
    monto_estimado: float | None = None
    monto_pagado: float | None = None
    estado: str | None = None
    sucursal: str | None = None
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
    historial_siniestros_aseg: int | None = None
    historial_siniestros_veh: int | None = None
    tipo_fraude_inyectado: str | None = None
    etiqueta_fraude_simulada: int | bool | None = None


@app.on_event("startup")
def on_startup():
    create_db_tables()


@app.get("/")
async def health_check():
    return {"status": "ok", "servicio": "API Antifraude"}


@app.post("/api/procesar-siniestro")
async def procesar_siniestro(
    siniestro: SiniestroInput,
    db: Session | None = Depends(get_db),
):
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

    siniestro_db = Siniestro(
        id_siniestro=siniestro.id_siniestro,
        id_poliza=siniestro.id_poliza,
        id_asegurado=siniestro.id_asegurado,
        id_vehiculo=siniestro.id_vehiculo,
        id_conductor=siniestro.id_conductor,
        id_proveedor=siniestro.id_proveedor,
        ramo=siniestro.ramo,
        cobertura=siniestro.cobertura,
        fecha_ocurrencia=siniestro.fecha_ocurrencia,
        fecha_reporte=siniestro.fecha_reporte,
        monto_reclamado=siniestro.monto_reclamado,
        monto_estimado=siniestro.monto_estimado,
        monto_pagado=siniestro.monto_pagado,
        estado=siniestro.estado,
        sucursal=siniestro.sucursal,
        descripcion=siniestro.descripcion,
        dias_desde_inicio_poliza=siniestro.dias_desde_inicio_poliza,
        dias_desde_fin_poliza=siniestro.dias_desde_fin_poliza,
        dias_entre_ocurrencia_reporte=siniestro.dias_entre_ocurrencia_reporte,
        historial_siniestros_aseg=siniestro.historial_siniestros_aseg
        if siniestro.historial_siniestros_aseg is not None
        else siniestro.historial_siniestros_asegurado,
        historial_siniestros_veh=siniestro.historial_siniestros_veh,
        tipo_fraude_inyectado=siniestro.tipo_fraude_inyectado,
        etiqueta_fraude_simulada=int(siniestro.etiqueta_fraude_simulada)
        if siniestro.etiqueta_fraude_simulada is not None
        else None,
        score_riesgo=score_final,
        estado_riesgo=estado,
    )
    guardado_en_db = False
    if db is not None:
        db.merge(siniestro_db)
        db.commit()
        guardado_en_db = True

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
        "guardado_en_db": guardado_en_db,
    }
