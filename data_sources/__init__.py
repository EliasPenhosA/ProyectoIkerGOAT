"""Fuentes de datos compartidas por los tres agentes. Cada módulo lee archivos de data/."""
from . import conapo, fundacion, salud, sep

__all__ = ["conapo", "fundacion", "salud", "sep"]
