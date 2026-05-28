# API Antifraude - Aseguradora del Sur

Backend en Python + FastAPI para el reto HackIAthon. El prototipo calcula un score de riesgo de posible fraude en siniestros y devuelve un semaforo: `Verde`, `Amarillo` o `Rojo`.

La solucion no acusa fraude ni rechaza casos automaticamente. Solo genera alertas explicables para apoyar la revision humana.

## Estructura del proyecto

```txt
requirements.txt
src/
  app/
    main.py
  features/
    nlp_engine.py
  models/
    ml_engine.py
  rules/
    rule_engine.py
```

## Que hace cada archivo

`requirements.txt`

Lista las dependencias necesarias para ejecutar el proyecto:

```txt
fastapi
uvicorn
pandas
scikit-learn
openai
python-dotenv
SQLAlchemy
psycopg[binary]
```

`src/app/main.py`

Es el punto principal de la API. Define el servidor FastAPI, recibe los datos del siniestro desde el frontend o Postman, llama a los motores de NLP, ML y reglas, y devuelve el resultado final en JSON.

Endpoint principal:

```txt
POST /api/procesar-siniestro
```

`src/features/nlp_engine.py`

Motor de procesamiento de texto. Usa TF-IDF y similitud coseno para comparar la descripcion del nuevo siniestro contra descripciones historicas falsas. Sirve para detectar narrativas similares o clonadas, como pide la regla RF-07 del reto.

`src/models/ml_engine.py`

Motor de Machine Learning. Usa `IsolationForest` de scikit-learn para detectar anomalias con datos mock. Por ahora evalua principalmente:

- `monto_reclamado`
- `dias_poliza`

Si el caso parece normal, devuelve un score bajo. Si parece anomalico, devuelve un score alto.

`src/rules/rule_engine.py`

Motor de reglas de negocio basado en el documento del reto. Evalua senales como:

- perdida total por robo
- documentos inconsistentes
- lista restrictiva simulada
- siniestro cerca del inicio o fin de vigencia
- demora en denuncia o reporte
- historial alto de siniestros
- proveedor recurrente
- monto cercano a suma asegurada

Devuelve puntos de riesgo y alertas explicables.

`src/db/database.py`

Configura la conexion a PostgreSQL usando la variable `DATABASE_URL` del archivo `.env`. Tambien expone la funcion `create_db_tables()`, que crea automaticamente las tablas cuando inicia FastAPI.

`src/entities/models.py`

Define las tablas con SQLAlchemy ORM:

- `siniestros`
- `polizas`
- `asegurados`
- `proveedores`
- `vehiculos`
- `documentos`

## Flujo general

```txt
Frontend o Postman
   |
   v
POST /api/procesar-siniestro
   |
   v
main.py recibe el siniestro
   |
   +--> nlp_engine.py calcula similitud textual
   |
   +--> ml_engine.py calcula anomalia
   |
   +--> rule_engine.py calcula reglas explicables
   |
   v
main.py combina los resultados
   |
   v
Devuelve score, estado, alertas y recomendacion
```

Clasificacion del score:

```txt
0 - 40    Verde
41 - 75   Amarillo
76 - 100  Rojo
```

## Como instalar

Desde la carpeta del proyecto:

```bash
python -m venv .venv
```

En Windows PowerShell:

```bash
.\.venv\Scripts\Activate.ps1
```

Instalar dependencias:

```bash
pip install -r requirements.txt
```

## Configurar PostgreSQL con Neon

El proyecto usa PostgreSQL desde el inicio. Para conectar Neon, copia el archivo de ejemplo:

```bash
copy .env.example .env
```

En PowerShell tambien puedes usar:

```bash
Copy-Item .env.example .env
```

Luego abre `.env` y reemplaza el valor de ejemplo por tu string real de Neon:

```txt
DATABASE_URL=postgresql://usuario:password@host.neon.tech/nombre_db?sslmode=require
```

Neon normalmente entrega una URL parecida a esa. El codigo la adapta internamente para usar el driver `psycopg`.

Cuando la API inicia, ejecuta:

```python
Base.metadata.create_all(bind=engine)
```

Eso crea automaticamente las tablas si no existen, parecido a `ddl-auto` en JPA para una demo.

Si el `.env` todavia tiene los valores de ejemplo, la API no se cae. En ese caso el endpoint responde con:

```json
"guardado_en_db": false
```

Cuando pegues la URL real de Neon, respondera:

```json
"guardado_en_db": true
```

## Como iniciar la API

Desde la raiz del proyecto:

```bash
uvicorn src.app.main:app --reload
```

Si estas usando directamente el Python del entorno virtual:

```bash
.\.venv\Scripts\python.exe -m uvicorn src.app.main:app --reload
```

La API queda disponible en:

```txt
http://127.0.0.1:8000
```

Documentacion automatica de FastAPI:

```txt
http://127.0.0.1:8000/docs
```

Al iniciar, FastAPI intenta crear estas tablas en PostgreSQL:

```txt
siniestros
polizas
asegurados
proveedores
vehiculos
documentos
```

## Endpoints CRUD

Todos los CRUDs se pueden probar desde:

```txt
http://127.0.0.1:8000/docs
```

Tambien se pueden usar desde Postman.

### Siniestros

```txt
GET    /api/siniestros
GET    /api/siniestros/{id_siniestro}
POST   /api/siniestros
PUT    /api/siniestros/{id_siniestro}
DELETE /api/siniestros/{id_siniestro}
```

Ejemplo `POST /api/siniestros`:

```json
{
  "id_siniestro": "S-100",
  "id_poliza": "P-100",
  "id_asegurado": "A-100",
  "ramo": "Vehiculos",
  "cobertura": "Choque",
  "fecha_ocurrencia": "2026-05-20",
  "fecha_reporte": "2026-05-21",
  "monto_reclamado": 1200,
  "descripcion": "Choque leve en interseccion",
  "documentos_completos": true
}
```

### Polizas

```txt
GET    /api/polizas
GET    /api/polizas/{id_poliza}
POST   /api/polizas
PUT    /api/polizas/{id_poliza}
DELETE /api/polizas/{id_poliza}
```

Ejemplo `POST /api/polizas`:

```json
{
  "id_poliza": "P-100",
  "id_asegurado": "A-100",
  "ramo": "Vehiculos",
  "fecha_inicio": "2026-01-01",
  "fecha_fin": "2026-12-31",
  "prima": 500,
  "suma_asegurada": 20000,
  "deducible": 300,
  "canal_venta": "Digital",
  "ciudad": "Guayaquil",
  "estado_poliza": "Activa"
}
```

### Asegurados

```txt
GET    /api/asegurados
GET    /api/asegurados/{id_asegurado}
POST   /api/asegurados
PUT    /api/asegurados/{id_asegurado}
DELETE /api/asegurados/{id_asegurado}
```

Ejemplo `POST /api/asegurados`:

```json
{
  "id_asegurado": "A-100",
  "segmento": "Particular",
  "antiguedad_meses": 24,
  "ciudad": "Quito",
  "num_polizas": 2,
  "reclamos_ultimos_12m": 1,
  "mora_actual": false,
  "score_cliente_simulado": 82,
  "lista_restrictiva": false
}
```

### Proveedores

```txt
GET    /api/proveedores
GET    /api/proveedores/{id_proveedor}
POST   /api/proveedores
PUT    /api/proveedores/{id_proveedor}
DELETE /api/proveedores/{id_proveedor}
```

Ejemplo `POST /api/proveedores`:

```json
{
  "id_proveedor": "PR-100",
  "tipo": "Taller",
  "ciudad": "Guayaquil",
  "reclamos_asociados": 4,
  "monto_promedio_reclamado": 1800,
  "pct_casos_observados": 12.5,
  "antiguedad_anos": 3,
  "lista_restrictiva": false
}
```

### Vehiculos

```txt
GET    /api/vehiculos
GET    /api/vehiculos/{id_vehiculo}
POST   /api/vehiculos
PUT    /api/vehiculos/{id_vehiculo}
DELETE /api/vehiculos/{id_vehiculo}
```

Ejemplo `POST /api/vehiculos`:

```json
{
  "id_vehiculo": "V-100",
  "id_poliza": "P-100",
  "placa": "ABC1234",
  "chasis": "CHASIS001",
  "motor": "MOTOR001",
  "marca": "Toyota",
  "modelo": "Corolla",
  "anio": 2022
}
```

### Documentos

```txt
GET    /api/documentos
GET    /api/documentos/{id_documento}
POST   /api/documentos
PUT    /api/documentos/{id_documento}
DELETE /api/documentos/{id_documento}
```

Ejemplo `POST /api/documentos`:

```json
{
  "id_documento": "D-100",
  "id_siniestro": "S-100",
  "tipo_documento": "Factura",
  "entregado": "Si",
  "legible": "Si",
  "fecha_emision": "2026-05-22",
  "inconsistencia_detectada": "No"
}
```

## Endpoint de agente explicativo

El prototipo incluye un endpoint basico para consultas en lenguaje natural:

```txt
POST /api/agente/consultar
```

Ejemplo:

```json
{
  "pregunta": "Cuantos casos rojos hay?"
}
```

Respuesta:

```json
{
  "respuesta": "Hay 0 casos en rojo de 1 siniestros. Los casos prioritarios son: ninguno.",
  "fuente": "Consulta sobre base de datos y reglas del prototipo. LLM pendiente.",
  "datos": {
    "total_siniestros": 1,
    "conteo_por_riesgo": {
      "Verde": 1
    },
    "casos_rojos_prioritarios": []
  }
}
```

Este endpoint ya ayuda a entender los casos guardados, pero todavia no usa un LLM real. Para la siguiente fase se puede conectar OpenAI o Claude para que el agente explique alertas, compare casos y responda preguntas mas abiertas.

## Como probar en Postman

1. Abrir Postman.
2. Crear una nueva request.
3. Seleccionar metodo `POST`.
4. Usar esta URL:

```txt
http://127.0.0.1:8000/api/procesar-siniestro
```

5. Ir a la pestana `Body`.
6. Seleccionar `raw`.
7. Seleccionar formato `JSON`.
8. Pegar uno de los ejemplos de abajo.
9. Presionar `Send`.

## Ejemplo Verde

Request:

```json
{
  "id_siniestro": "S-001",
  "descripcion": "Raspon leve en parqueadero",
  "monto_reclamado": 500,
  "dias_poliza": 200
}
```

Respuesta esperada:

```json
{
  "id_siniestro": "S-001",
  "score_riesgo": 20,
  "estado": "Verde",
  "alerta_nlp": "Similitud textual del 9.78% detectada.",
  "alertas": [],
  "recomendacion": "Continuar flujo operativo normal.",
  "resumen_ia": "Texto generado por IA: Todo ok",
  "guardado_en_db": true
}
```

## Ejemplo Amarillo

Request:

```json
{
  "id_siniestro": "S-002",
  "descripcion": "Me chocaron por detras y el auto huyo",
  "monto_reclamado": 600,
  "dias_poliza": 210
}
```

Respuesta esperada:

```json
{
  "id_siniestro": "S-002",
  "score_riesgo": 55,
  "estado": "Amarillo",
  "alerta_nlp": "Similitud textual del 72.56% detectada.",
  "alertas": [
    {
      "codigo": "NLP-01",
      "nivel": "Amarillo",
      "motivo": "Narrativa similar a reclamos historicos."
    }
  ],
  "recomendacion": "Solicitar validacion documental adicional.",
  "resumen_ia": "Texto generado por IA: Todo ok",
  "guardado_en_db": true
}
```

## Ejemplo Rojo

Request:

```json
{
  "id_siniestro": "S-003",
  "descripcion": "Accidente en la via a la costa con fuga",
  "monto_reclamado": 15000,
  "dias_poliza": 2,
  "cobertura": "Perdida Total por Robo",
  "documentos_inconsistentes": true,
  "dias_desde_inicio_poliza": 1,
  "dias_entre_ocurrencia_reporte": 5
}
```

Respuesta esperada:

```json
{
  "id_siniestro": "S-003",
  "score_riesgo": 90,
  "estado": "Rojo",
  "alerta_nlp": "Similitud textual del 100.0% detectada.",
  "alertas": [
    {
      "codigo": "RF-01",
      "nivel": "Rojo",
      "motivo": "Cobertura de perdida total por robo requiere revision prioritaria."
    },
    {
      "codigo": "RF-02",
      "nivel": "Rojo",
      "motivo": "Se reportan documentos inconsistentes o posiblemente alterados."
    },
    {
      "codigo": "RF-05",
      "nivel": "Amarillo",
      "motivo": "Siniestro extremo al borde de vigencia menor o igual a 48 horas."
    },
    {
      "codigo": "RF-06",
      "nivel": "Amarillo",
      "motivo": "Demora atipica en denuncia de robo mayor a 4 dias."
    },
    {
      "codigo": "RF-07",
      "nivel": "Amarillo",
      "motivo": "Narrativa clonada con similitud textual superior al 85%."
    }
  ],
  "recomendacion": "Priorizar revision humana especializada.",
  "resumen_ia": "Texto generado por IA: Todo ok",
  "guardado_en_db": true
}
```

## Campos principales que acepta el endpoint

Obligatorios:

- `id_siniestro`
- `descripcion`
- `monto_reclamado`
- `dias_poliza`

Opcionales:

- `id_poliza`
- `id_asegurado`
- `id_vehiculo`
- `id_conductor`
- `id_proveedor`
- `cobertura`
- `monto_estimado`
- `monto_pagado`
- `documentos_completos`
- `documentos_inconsistentes`
- `dias_desde_inicio_poliza`
- `dias_desde_fin_poliza`
- `dias_entre_ocurrencia_reporte`
- `historial_siniestros_aseg`
- `historial_siniestros_veh`
- `tipo_fraude_inyectado`
- `etiqueta_fraude_simulada`
- `proveedor_recurrente`
- `en_lista_restrictiva`
- `tercero_identificado`
- `suma_asegurada`

## Pendiente para la siguiente fase

- Reemplazar los datos mock por el dataset real cuando este disponible.
- Conectar una API key real de OpenAI o Claude para generar explicaciones con LLM.
- Guardar historico real de siniestros en una base de datos o archivo CSV.
- Agregar endpoints para dashboard, listado de casos y filtros.
