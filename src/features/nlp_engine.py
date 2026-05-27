from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def calcular_similitud_textual(texto_nuevo, textos_historicos):
    """
    Compara la descripcion del choque nuevo con la base historica.
    Retorna el porcentaje maximo de similitud.
    """
    if not textos_historicos:
        return 0.0

    textos = [texto_nuevo] + textos_historicos
    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform(textos)

    similitudes = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:])
    max_similitud = similitudes.max() * 100

    return round(max_similitud, 2)


if __name__ == "__main__":
    resultado = calcular_similitud_textual(
        "Me chocaron por detras",
        ["Impacto trasero en el auto", "Me chocaron por detras"],
    )
    print(f"Similitud de prueba: {resultado}%")
