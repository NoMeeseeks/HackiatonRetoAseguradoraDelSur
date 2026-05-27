from sqlalchemy import Boolean, Date, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.db.database import Base


class Poliza(Base):
    __tablename__ = "polizas"

    id_poliza: Mapped[str] = mapped_column(String(80), primary_key=True, index=True)
    id_asegurado: Mapped[str | None] = mapped_column(String(80), index=True)
    ramo: Mapped[str | None] = mapped_column(String(80))
    fecha_inicio: Mapped[Date | None] = mapped_column(Date)
    fecha_fin: Mapped[Date | None] = mapped_column(Date)
    prima: Mapped[float | None] = mapped_column(Float)
    suma_asegurada: Mapped[float | None] = mapped_column(Float)
    deducible: Mapped[float | None] = mapped_column(Float)
    canal_venta: Mapped[str | None] = mapped_column(String(120))
    ciudad: Mapped[str | None] = mapped_column(String(120))
    estado_poliza: Mapped[str | None] = mapped_column(String(80))


class Asegurado(Base):
    __tablename__ = "asegurados"

    id_asegurado: Mapped[str] = mapped_column(String(80), primary_key=True, index=True)
    segmento: Mapped[str | None] = mapped_column(String(80))
    antiguedad: Mapped[int | None] = mapped_column(Integer)
    ciudad: Mapped[str | None] = mapped_column(String(120))
    numero_polizas: Mapped[int | None] = mapped_column(Integer)
    reclamos_ultimos_12_meses: Mapped[int | None] = mapped_column(Integer)
    mora_actual: Mapped[bool] = mapped_column(Boolean, default=False)
    score_cliente_simulado: Mapped[float | None] = mapped_column(Float)


class Proveedor(Base):
    __tablename__ = "proveedores"

    id_proveedor: Mapped[str] = mapped_column(String(80), primary_key=True, index=True)
    tipo: Mapped[str | None] = mapped_column(String(80))
    ciudad: Mapped[str | None] = mapped_column(String(120))
    reclamos_asociados: Mapped[int | None] = mapped_column(Integer)
    monto_promedio_reclamado: Mapped[float | None] = mapped_column(Float)
    porcentaje_casos_observados: Mapped[float | None] = mapped_column(Float)
    antiguedad: Mapped[int | None] = mapped_column(Integer)


class Siniestro(Base):
    __tablename__ = "siniestros"

    id_siniestro: Mapped[str] = mapped_column(String(80), primary_key=True, index=True)
    id_poliza: Mapped[str | None] = mapped_column(String(80), index=True)
    id_asegurado: Mapped[str | None] = mapped_column(String(80), index=True)
    ramo: Mapped[str | None] = mapped_column(String(80))
    cobertura: Mapped[str | None] = mapped_column(String(120))
    fecha_ocurrencia: Mapped[Date | None] = mapped_column(Date)
    fecha_reporte: Mapped[Date | None] = mapped_column(Date)
    monto_reclamado: Mapped[float] = mapped_column(Float)
    monto_estimado: Mapped[float | None] = mapped_column(Float)
    monto_pagado: Mapped[float | None] = mapped_column(Float)
    estado: Mapped[str | None] = mapped_column(String(80))
    sucursal: Mapped[str | None] = mapped_column(String(120))
    descripcion: Mapped[str] = mapped_column(Text)
    documentos_completos: Mapped[bool] = mapped_column(Boolean, default=True)
    beneficiario: Mapped[str | None] = mapped_column(String(160))
    dias_desde_inicio_poliza: Mapped[int | None] = mapped_column(Integer)
    dias_desde_fin_poliza: Mapped[int | None] = mapped_column(Integer)
    dias_entre_ocurrencia_reporte: Mapped[int | None] = mapped_column(Integer)
    historial_siniestros_asegurado: Mapped[int | None] = mapped_column(Integer)
    etiqueta_fraude_simulada: Mapped[int | None] = mapped_column(Integer)
    score_riesgo: Mapped[float | None] = mapped_column(Float)
    estado_riesgo: Mapped[str | None] = mapped_column(String(40))


class Documento(Base):
    __tablename__ = "documentos"

    id_documento: Mapped[str] = mapped_column(String(80), primary_key=True, index=True)
    id_siniestro: Mapped[str] = mapped_column(String(80), index=True)
    tipo_documento: Mapped[str | None] = mapped_column(String(120))
    entregado: Mapped[bool] = mapped_column(Boolean, default=False)
    legible: Mapped[bool] = mapped_column(Boolean, default=True)
    fecha_emision: Mapped[Date | None] = mapped_column(Date)
    inconsistencia_detectada: Mapped[bool] = mapped_column(Boolean, default=False)
    observacion: Mapped[str | None] = mapped_column(Text)
