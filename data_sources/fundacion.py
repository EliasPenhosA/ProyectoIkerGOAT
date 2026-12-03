"""Información de Fundación México Vivo.

- mexico_vivo_programas.csv: programas, servicios y campañas de la Fundación (resumen de su sitio web).
"""
from .base import leer_csv, normalizar


def programas() -> list[dict]:
    """Todos los programas, servicios y campañas registrados."""
    return [dict(r) for r in leer_csv("mexico_vivo_programas.csv")]


def buscar_programa(nombre: str) -> list[dict]:
    """Programas cuyo nombre contiene el texto buscado (sin importar acentos ni mayúsculas)."""
    buscado = normalizar(nombre)
    return [p for p in programas() if buscado in normalizar(p["nombre"])]
