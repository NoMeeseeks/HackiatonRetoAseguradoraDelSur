from datetime import date

from pydantic import BaseModel, ConfigDict


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class AseguradoBase(BaseModel):
    segmento: str | None = None
    antiguedad_meses: int | None = None
    ciudad: str | None = None
    num_polizas: int | None = None
    reclamos_ultimos_12m: int | None = None
    mora_actual: bool = False
    score_cliente_simulado: int | None = None
    lista_restrictiva: bool = False


class AseguradoCreate(AseguradoBase):
    id_asegurado: str


class AseguradoUpdate(BaseModel):
    segmento: str | None = None
    antiguedad_meses: int | None = None
    ciudad: str | None = None
    num_polizas: int | None = None
    reclamos_ultimos_12m: int | None = None
    mora_actual: bool | None = None
    score_cliente_simulado: int | None = None
    lista_restrictiva: bool | None = None


class AseguradoOut(AseguradoCreate, ORMBase):
    pass


class ProveedorBase(BaseModel):
    tipo: str | None = None
    ciudad: str | None = None
    reclamos_asociados: int | None = None
    monto_promedio_reclamado: float | None = None
    pct_casos_observados: float | None = None
    antiguedad_anos: int | None = None
    lista_restrictiva: bool = False


class ProveedorCreate(ProveedorBase):
    id_proveedor: str


class ProveedorUpdate(BaseModel):
    tipo: str | None = None
    ciudad: str | None = None
    reclamos_asociados: int | None = None
    monto_promedio_reclamado: float | None = None
    pct_casos_observados: float | None = None
    antiguedad_anos: int | None = None
    lista_restrictiva: bool | None = None


class ProveedorOut(ProveedorCreate, ORMBase):
    pass


class PolizaBase(BaseModel):
    id_asegurado: str | None = None
    ramo: str | None = None
    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    prima: float | None = None
    suma_asegurada: float | None = None
    deducible: float | None = None
    canal_venta: str | None = None
    ciudad: str | None = None
    estado_poliza: str | None = None


class PolizaCreate(PolizaBase):
    id_poliza: str


class PolizaUpdate(PolizaBase):
    pass


class PolizaOut(PolizaCreate, ORMBase):
    pass


class VehiculoBase(BaseModel):
    id_poliza: str | None = None
    placa: str | None = None
    chasis: str | None = None
    motor: str | None = None
    marca: str | None = None
    modelo: str | None = None
    anio: int | None = None


class VehiculoCreate(VehiculoBase):
    id_vehiculo: str


class VehiculoUpdate(VehiculoBase):
    pass


class VehiculoOut(VehiculoCreate, ORMBase):
    pass


class SiniestroBase(BaseModel):
    id_poliza: str | None = None
    id_asegurado: str | None = None
    id_vehiculo: str | None = None
    id_conductor: str | None = None
    id_proveedor: str | None = None
    ramo: str | None = None
    cobertura: str | None = None
    fecha_ocurrencia: date | None = None
    fecha_reporte: date | None = None
    monto_reclamado: float
    monto_estimado: float | None = None
    monto_pagado: float | None = None
    estado: str | None = None
    sucursal: str | None = None
    descripcion: str
    dias_desde_inicio_poliza: int | None = None
    dias_desde_fin_poliza: int | None = None
    dias_entre_ocurrencia_reporte: int | None = None
    historial_siniestros_aseg: int | None = None
    historial_siniestros_veh: int | None = None
    tipo_fraude_inyectado: str | None = None
    etiqueta_fraude_simulada: int | None = None
    score_riesgo: float | None = None
    estado_riesgo: str | None = None


class SiniestroCreate(SiniestroBase):
    id_siniestro: str


class SiniestroUpdate(BaseModel):
    id_poliza: str | None = None
    id_asegurado: str | None = None
    id_vehiculo: str | None = None
    id_conductor: str | None = None
    id_proveedor: str | None = None
    ramo: str | None = None
    cobertura: str | None = None
    fecha_ocurrencia: date | None = None
    fecha_reporte: date | None = None
    monto_reclamado: float | None = None
    monto_estimado: float | None = None
    monto_pagado: float | None = None
    estado: str | None = None
    sucursal: str | None = None
    descripcion: str | None = None
    dias_desde_inicio_poliza: int | None = None
    dias_desde_fin_poliza: int | None = None
    dias_entre_ocurrencia_reporte: int | None = None
    historial_siniestros_aseg: int | None = None
    historial_siniestros_veh: int | None = None
    tipo_fraude_inyectado: str | None = None
    etiqueta_fraude_simulada: int | None = None
    score_riesgo: float | None = None
    estado_riesgo: str | None = None


class SiniestroOut(SiniestroCreate, ORMBase):
    pass


class DocumentoBase(BaseModel):
    id_siniestro: str
    tipo_documento: str | None = None
    entregado: str | None = None
    legible: str | None = None
    fecha_emision: date | None = None
    inconsistencia_detectada: str | None = None
    observacion: str | None = None


class DocumentoCreate(DocumentoBase):
    id_documento: str


class DocumentoUpdate(BaseModel):
    id_siniestro: str | None = None
    tipo_documento: str | None = None
    entregado: str | None = None
    legible: str | None = None
    fecha_emision: date | None = None
    inconsistencia_detectada: str | None = None
    observacion: str | None = None


class DocumentoOut(DocumentoCreate, ORMBase):
    pass


class AgentePregunta(BaseModel):
    pregunta: str


class AgenteRespuesta(BaseModel):
    respuesta: str
    fuente: str
    datos: dict
