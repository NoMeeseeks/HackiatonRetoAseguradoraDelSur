from __future__ import annotations

import json
import os

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()


SYSTEM_INSTRUCTIONS = """
Eres un agente IA antifraude para una aseguradora.
Tu tarea es ayudar a analistas humanos a entender alertas de posible fraude.
Nunca acuses fraude confirmado, nunca recomiendes negar pagos automaticamente y nunca emitas conclusiones legales.
Usa lenguaje prudente: "posible fraude", "requiere revision", "alerta para analista".
Responde en espanol, claro, ejecutivo y accionable.
Basate solo en el contexto JSON entregado por el backend.
"""


def is_openai_configured() -> bool:
    return bool(os.getenv("OPENAI_API_KEY"))


def ask_openai_agent(question: str, context: dict) -> dict:
    if not is_openai_configured():
        return {
            "enabled": False,
            "answer": None,
            "model": None,
            "error": "OPENAI_API_KEY no configurada.",
        }

    model = os.getenv("OPENAI_MODEL", "gpt-5.5")
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    response = client.responses.create(
        model=model,
        instructions=SYSTEM_INSTRUCTIONS,
        input=(
            "Pregunta del analista:\n"
            f"{question}\n\n"
            "Contexto JSON del sistema antifraude:\n"
            f"{json.dumps(context, ensure_ascii=False, default=str)}"
        ),
        max_output_tokens=1200,
        reasoning={"effort": "low"},
    )

    return {
        "enabled": True,
        "answer": response.output_text,
        "model": model,
        "error": None,
    }
