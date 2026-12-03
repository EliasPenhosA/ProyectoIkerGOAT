"""Utilidades comunes para leer los archivos de data/.

Todos los agentes leen de la misma carpeta: <raíz del proyecto>/data
(se puede cambiar con la variable de entorno PROYECTO_DATA_DIR).
"""
import csv
import os
import unicodedata
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(os.getenv("PROYECTO_DATA_DIR", Path(__file__).resolve().parent.parent / "data"))


@lru_cache(maxsize=None)
def leer_csv(nombre: str) -> tuple[dict, ...]:
    """Lee data/<nombre> una sola vez y lo deja en memoria.

    Se abre con utf-8-sig para quitar el BOM que dejan Excel y los portales de datos abiertos.
    Regresa una tupla para que nadie modifique por accidente la copia en memoria.
    """
    ruta = DATA_DIR / nombre
    if not ruta.exists():
        raise FileNotFoundError(f"No encuentro {ruta}. Revisa la carpeta data/.")
    with open(ruta, newline="", encoding="utf-8-sig") as f:
        return tuple(csv.DictReader(f))


def normalizar(texto: str | None) -> str:
    """Minúsculas, sin acentos y sin espacios de más, para comparar nombres.

    Ejemplo: "  Ecatepec de  MORELOS " -> "ecatepec de morelos"
    """
    if not texto:
        return ""
    sin_acentos = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sin_acentos.lower().split())
