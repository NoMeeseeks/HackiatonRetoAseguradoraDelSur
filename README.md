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
documentos
```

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
- `ramo`
- `cobertura`
- `monto_estimado`
- `monto_pagado`
- `sucursal`
- `documentos_completos`
- `documentos_inconsistentes`
- `beneficiario`
- `dias_desde_inicio_poliza`
- `dias_desde_fin_poliza`
- `dias_entre_ocurrencia_reporte`
- `historial_siniestros_asegurado`
- `proveedor_recurrente`
- `en_lista_restrictiva`
- `tercero_identificado`
- `suma_asegurada`

## Pendiente para la siguiente fase

- Reemplazar los datos mock por el dataset real cuando este disponible.
- Conectar una API key real de OpenAI o Claude para generar explicaciones con LLM.
- Guardar historico real de siniestros en una base de datos o archivo CSV.
- Agregar endpoints para dashboard, listado de casos y filtros.
