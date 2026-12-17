import os

from google import genai
from google.genai import types

INSTRUCAO_SISTEMA = (
    "Você é um assistente de helpdesk de TI. "
    "Responda em português, de forma clara, educada e objetiva."
)
TIMEOUT_MS = 4000


def responder_com_llm(mensagem: str) -> str | None:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or not mensagem or not mensagem.strip():
        return None

    try:
        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=TIMEOUT_MS),
        )
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=mensagem.strip(),
            config=types.GenerateContentConfig(
                system_instruction=INSTRUCAO_SISTEMA,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            ),
        )
        texto = (response.text or "").strip()
        return texto or None
    except Exception:
        return None
