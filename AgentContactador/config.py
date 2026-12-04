"""Configuración central del agente Contactador: .env, modelo y rutas."""
import os
from pathlib import Path

from dotenv import load_dotenv

from data_sources.base import DATA_DIR  # carpeta data/ compartida por todos los agentes

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# Bitácora de correos enviados (la única escritura del Contactador; ver enviar_correo en agent.py) Esto lo hicimos para que no se manden mails, pero se refleje lo que se haría en la bitácora. Se puede cambiar a un archivo real para mandar correos.
BITACORA_PATH = DATA_DIR / "bitacora_contactos.jsonl"

AGENT_MODEL = os.getenv("AGENT_MODEL", "anthropic/claude-sonnet-5-5")


def check_api_key() -> bool:
    """True si hay llave para el proveedor del modelo elegido (no imprime su valor)."""
    var = "GOOGLE_API_KEY" if AGENT_MODEL.startswith("gemini") else "ANTHROPIC_API_KEY"
    return bool(os.getenv(var))


def build_model():
    """Gemini nativo si AGENT_MODEL empieza con 'gemini'; si no se conecta al claude de antropic"""
    from google.adk.models.google_llm import Gemini
    from google.genai import types

    if AGENT_MODEL.startswith("gemini"):
        # 429 = cuota por minuto excedida, 503 = modelo saturado → esperar y reintentar
        return Gemini(
            model=AGENT_MODEL,
            retry_options=types.HttpRetryOptions(
                attempts=4, initial_delay=10, max_delay=60, http_status_codes=[429, 503]
            ),
        )
    from google.adk.models.lite_llm import LiteLlm

    return LiteLlm(model=AGENT_MODEL)
