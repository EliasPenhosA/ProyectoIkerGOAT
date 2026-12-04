"""Fuentes de datos compartidas por los tres agentes. Cada módulo lee archivos de data/."""
from . import bitacora, conapo, fundacion, salud, sep

__all__ = ["bitacora", "conapo", "fundacion", "salud", "sep"]
