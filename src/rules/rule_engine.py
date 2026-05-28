def evaluar_reglas_negocio(datos):
    """
    Evalua reglas explicables del reto y retorna puntos/alertas.
    Las reglas generan senales para revision humana, no acusaciones.
    """
    alertas = []
    puntos = 0

    cobertura = (datos.get("cobertura") or "").lower()
    documentos_completos = datos.get("documentos_completos", True)
    documentos_inconsistentes = datos.get("documentos_inconsistentes", False)
    en_lista_restrictiva = datos.get("en_lista_restrictiva", False)
    dias_inicio = datos.get("dias_desde_inicio_poliza")
    dias_fin = datos.get("dias_desde_fin_poliza")
    dias_reporte = datos.get("dias_entre_ocurrencia_reporte", 0)
    historial = datos.get("historial_siniestros_aseg")
    if historial is None:
        historial = datos.get("historial_siniestros_asegurado", 0)
    historial_veh = datos.get("historial_siniestros_veh", 0) or 0
    proveedor_recurrente = datos.get("proveedor_recurrente", False)
    tercero_identificado = datos.get("tercero_identificado", True)
    suma_asegurada = datos.get("suma_asegurada")
    monto_reclamado = datos.get("monto_reclamado", 0)

    if "perdida total" in cobertura and "robo" in cobertura:
        puntos += 30
        alertas.append(
            {
                "codigo": "RF-01",
                "nivel": "Rojo",
                "motivo": "Cobertura de perdida total por robo requiere revision prioritaria.",
            }
        )

    if documentos_inconsistentes:
        puntos += 25
        alertas.append(
            {
                "codigo": "RF-02",
                "nivel": "Rojo",
                "motivo": "Se reportan documentos inconsistentes o posiblemente alterados.",
            }
        )

    if en_lista_restrictiva:
        puntos += 25
        alertas.append(
            {
                "codigo": "RF-03",
                "nivel": "Rojo",
                "motivo": "Coincidencia con lista restrictiva simulada.",
            }
        )

    borde_vigencia = min(
        [valor for valor in [dias_inicio, dias_fin] if valor is not None],
        default=None,
    )
    if borde_vigencia is not None:
        if borde_vigencia <= 2:
            puntos += 12
            alertas.append(
                {
                    "codigo": "RF-05",
                    "nivel": "Amarillo",
                    "motivo": "Siniestro extremo al borde de vigencia menor o igual a 48 horas.",
                }
            )
        elif borde_vigencia <= 10:
            puntos += 8
            alertas.append(
                {
                    "codigo": "VIG-01",
                    "nivel": "Amarillo",
                    "motivo": "Reclamo muy cercano al inicio o fin de la poliza.",
                }
            )
        elif borde_vigencia <= 30:
            puntos += 4
            alertas.append(
                {
                    "codigo": "VIG-02",
                    "nivel": "Amarillo",
                    "motivo": "Reclamo cercano al borde de vigencia.",
                }
            )

    if "robo" in cobertura and dias_reporte > 4:
        puntos += 8
        alertas.append(
            {
                "codigo": "RF-06",
                "nivel": "Amarillo",
                "motivo": "Demora atipica en denuncia de robo mayor a 4 dias.",
            }
        )
    elif dias_reporte > 7:
        puntos += 5
        alertas.append(
            {
                "codigo": "REP-01",
                "nivel": "Amarillo",
                "motivo": "Reporte tardio del evento mayor a 7 dias.",
            }
        )

    if historial >= 3:
        puntos += 8
        alertas.append(
            {
                "codigo": "FREC-01",
                "nivel": "Amarillo",
                "motivo": "Alta frecuencia de reclamos del asegurado.",
            }
        )
    elif historial == 2:
        puntos += 4
        alertas.append(
            {
                "codigo": "FREC-02",
                "nivel": "Amarillo",
                "motivo": "Frecuencia moderada de reclamos del asegurado.",
            }
        )

    if historial_veh >= 3:
        puntos += 6
        alertas.append(
            {
                "codigo": "FREC-VEH-01",
                "nivel": "Amarillo",
                "motivo": "Alta frecuencia de siniestros asociados al vehiculo.",
            }
        )
    elif historial_veh == 2:
        puntos += 3
        alertas.append(
            {
                "codigo": "FREC-VEH-02",
                "nivel": "Amarillo",
                "motivo": "Frecuencia moderada de siniestros asociados al vehiculo.",
            }
        )

    if proveedor_recurrente:
        puntos += 5
        alertas.append(
            {
                "codigo": "PROV-01",
                "nivel": "Amarillo",
                "motivo": "Beneficiario o proveedor recurrente en casos observados.",
            }
        )

    if documentos_completos is False:
        puntos += 4
        alertas.append(
            {
                "codigo": "DOC-01",
                "nivel": "Amarillo",
                "motivo": "Documentacion incompleta para el analisis.",
            }
        )

    if tercero_identificado is False:
        puntos += 5
        alertas.append(
            {
                "codigo": "TER-01",
                "nivel": "Amarillo",
                "motivo": "Evento sin tercero identificado.",
            }
        )

    if suma_asegurada and monto_reclamado / suma_asegurada >= 0.95:
        puntos += 5
        alertas.append(
            {
                "codigo": "MONTO-01",
                "nivel": "Amarillo",
                "motivo": "Monto reclamado cercano o superior a la suma asegurada.",
            }
        )

    return {"puntos": min(puntos, 100), "alertas": alertas}
