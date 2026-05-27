import pandas as pd
from sklearn.ensemble import IsolationForest


def calcular_score_anomalia(datos_siniestro):
    """
    Recibe un diccionario con los datos del siniestro.
    Retorna un score de riesgo de 0 a 100.
    """
    mock_data = pd.DataFrame(
        {
            "monto_reclamado": [500, 1200, 800, 450, 15000],
            "dias_poliza": [200, 150, 300, 180, 2],
        }
    )

    modelo = IsolationForest(contamination=0.2, random_state=42)
    modelo.fit(mock_data)

    caso_nuevo = pd.DataFrame([datos_siniestro])
    prediccion = modelo.predict(caso_nuevo)[0]

    return 85 if prediccion == -1 else 20
