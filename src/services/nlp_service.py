from __future__ import annotations

from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def calculate_text_similarity(target_text: str, historical_texts: list[str]) -> dict:
    clean_historical = [text for text in historical_texts if text and text != target_text]
    if not target_text or not clean_historical:
        return {"max_similarity": 0.0, "matched_text": None, "text_risk_score": 0.0}

    texts = [target_text] + clean_historical
    matrix = TfidfVectorizer().fit_transform(texts)
    similarities = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
    best_index = int(similarities.argmax())
    max_similarity = float(similarities[best_index])

    return {
        "max_similarity": round(max_similarity, 4),
        "matched_text": clean_historical[best_index],
        "text_risk_score": round(min(max_similarity * 100, 100), 2),
    }


def nlp_patterns(claims) -> dict:
    descriptions = [claim.descripcion for claim in claims if claim.descripcion]
    repeated = [
        {"descripcion": text, "count": count}
        for text, count in Counter(descriptions).most_common(20)
        if count > 1
    ]

    cloned_pairs = []
    if len(descriptions) >= 2:
        matrix = TfidfVectorizer().fit_transform(descriptions)
        similarities = cosine_similarity(matrix)
        for i in range(len(descriptions)):
            for j in range(i + 1, len(descriptions)):
                score = float(similarities[i, j])
                if score >= 0.85:
                    cloned_pairs.append(
                        {
                            "descripcion_a": descriptions[i],
                            "descripcion_b": descriptions[j],
                            "similarity": round(score, 4),
                        }
                    )
                    if len(cloned_pairs) >= 50:
                        break
            if len(cloned_pairs) >= 50:
                break

    return {
        "narrativas_repetidas": repeated,
        "reclamos_con_descripciones_clonadas": cloned_pairs,
        "total_descripciones_analizadas": len(descriptions),
    }
