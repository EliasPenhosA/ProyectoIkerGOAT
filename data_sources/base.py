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


# Nombre corto de cada estado, igual al que usan la SEP (infoEscuelas.csv) y salud.py
ESTADOS = ["Aguascalientes", "Baja California Sur", "Baja California", "Campeche", "Chiapas",
           "Chihuahua", "Ciudad de México", "Coahuila", "Colima", "Durango", "Guanajuato",
           "Guerrero", "Hidalgo", "Jalisco", "México", "Michoacán", "Morelos", "Nayarit",
           "Nuevo León", "Oaxaca", "Puebla", "Querétaro", "Quintana Roo", "San Luis Potosí",
           "Sinaloa", "Sonora", "Tabasco", "Tamaulipas", "Tlaxcala", "Veracruz", "Yucatán",
           "Zacatecas"]
_ALIAS_ESTADO = {"coahuila de zaragoza": "Coahuila", "michoacan de ocampo": "Michoacán",
                 "veracruz de ignacio de la llave": "Veracruz", "estado de mexico": "México",
                 "edomex": "México", "edo mex": "México", "cdmx": "Ciudad de México",
                 "distrito federal": "Ciudad de México"}


def estado_canonico(texto: str) -> str:
    """Nombre corto del estado ("Coahuila de Zaragoza" -> "Coahuila", "Estado de México" -> "México").

    CONAPO usa nombres largos y la SEP cortos; con esto se pueden comparar. "" si no se reconoce.
    """
    n = normalizar(texto)
    if n in _ALIAS_ESTADO:
        return _ALIAS_ESTADO[n]
    return next((e for e in ESTADOS if normalizar(e) == n), "")


def mismo_estado(filtro: str, estado: str) -> bool:
    """Filtro de estado escrito por el usuario (vacío = todos). Acepta nombre corto, largo o parcial."""
    if not filtro:
        return True
    canon = estado_canonico(filtro)
    return estado == canon if canon else normalizar(filtro) in normalizar(estado)
