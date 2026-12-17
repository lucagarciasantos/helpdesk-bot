import os

from google import genai
from google.genai import types

INSTRUCAO_SISTEMA = (
    "Você é um assistente de helpdesk de TI. "
    "Responda em português, de forma clara, educada e objetiva."
)


def responder_com_llm(mensagem: str) -> str | None:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or not mensagem or not mensagem.strip():
        return None

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=mensagem.strip(),
            config=types.GenerateContentConfig(
                system_instruction=INSTRUCAO_SISTEMA,
            ),
        )
        texto = (response.text or "").strip()
        return texto or None
    except Exception:
        return None
