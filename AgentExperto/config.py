"""Configuración central del Experto de la Fundación: .env, modelo, rutas y escenario de recursos."""
import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
DATA_DIR = Path(os.getenv("PROYECTO_DATA_DIR", PROJECT_DIR / "data"))  # datos compartidos del proyecto

load_dotenv(BASE_DIR / ".env")

# Sólo Anthropic (Claude vía LiteLLM). Dos niveles:
#   cotidiano → Haiku: respuestas rápidas y baratas (consultas, evaluar con reglas en código).
#   experto   → Sonnet: razonamiento más largo (auditar y decidir una intervención).
MODELO_COTIDIANO = os.getenv("MODELO_COTIDIANO", "anthropic/claude-haiku-5-5")
MODELO_EXPERTO = os.getenv("MODELO_EXPERTO", "anthropic/claude-sonnet-5-5")

# Escenario de recursosFalsosFundacion.csv que representa "lo que hay hoy" (1 a 100).
ESCENARIO_RECURSOS = int(os.getenv("ESCENARIO_RECURSOS", "1"))
# "Hoy" del sistema (ventana de 12 meses para no duplicar). Fíjenlo para pruebas reproducibles.
FECHA_HOY = os.getenv("FECHA_HOY", date.today().isoformat())
# Historial: la bitácora de contactos que escribe el Contactador (mismo archivo y variable).
BITACORA_PATH = Path(os.getenv("CONTACTADOR_BITACORA", DATA_DIR / "bitacora_contactos.jsonl"))


def check_api_key() -> bool:
    """True si hay ANTHROPIC_API_KEY en el entorno o en el .env (no imprime su valor)."""
    return bool(os.getenv("ANTHROPIC_API_KEY"))


def build_model(tipo: str = "cotidiano"):
    """Claude vía LiteLLM. tipo: "cotidiano" (Haiku) | "experto" (Sonnet).

    LiteLLM lee ANTHROPIC_API_KEY. No se fija temperatura: los Claude actuales rechazan valores
    distintos al de por defecto. num_retries reintenta 429/5xx (cuota o modelo saturado).
    """
    from google.adk.models.lite_llm import LiteLlm

    if tipo not in ("cotidiano", "experto"):
        raise ValueError(f"tipo de modelo desconocido: {tipo!r} (usa 'cotidiano' o 'experto')")
    modelo = MODELO_EXPERTO if tipo == "experto" else MODELO_COTIDIANO
    return LiteLlm(model=modelo, max_tokens=16000, num_retries=3)
