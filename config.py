"""Configuración compartida por los tres agentes: la llave y los modelos salen del .env de la raíz."""
import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

# Solo Anthropic (Claude vía LiteLLM). Dos niveles:
#   cotidiano -> Haiku: el Evaluador (el veredicto lo calculan reglas en código; el modelo llama y redacta).
#   experto   -> Sonnet: el Experto (audita y decide) y el Contactador (redacta el correo).
MODELO_COTIDIANO = os.getenv("MODELO_COTIDIANO", "anthropic/claude-haiku-5-5")
MODELO_EXPERTO = os.getenv("MODELO_EXPERTO", "anthropic/claude-sonnet-5-5")

# Escenario de recursosFalsosFundacion.csv que representa "lo que hay hoy" (1 a 100). Lo usa el Experto.
ESCENARIO_RECURSOS = int(os.getenv("ESCENARIO_RECURSOS", "1"))
# "Hoy" del sistema, para la ventana de 12 meses sin repetir programa. Fíjenlo para pruebas reproducibles.
FECHA_HOY = os.getenv("FECHA_HOY", date.today().isoformat())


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
