"""Información de Fundación México Vivo.

- mexico_vivo_programas.csv: programas, servicios y campañas de la Fundación (resumen de su sitio web).
- parametrosProgramasFalsos.csv: costos, cupo, niveles, horas y kits por programa (SINTÉTICO).
- recursosFalsosFundacion.csv: escenarios de recursos de la Fundación (SINTÉTICO).
"""
import re
from functools import lru_cache

from .base import leer_csv, normalizar


def _program_id(nombre: str) -> str:
    """Clave estable del programa: "PARESS (PARESS2030)" -> "paress", "Generación Viva" -> "generacion_viva"."""
    sin_parentesis = re.sub(r"\(.*?\)", "", nombre)
    return re.sub(r"[^a-z0-9]+", "_", normalizar(sin_parentesis)).strip("_")


def programas() -> list[dict]:
    """Todos los programas, servicios y campañas registrados, cada uno con su program_id."""
    return [{"program_id": _program_id(r["nombre"]), **r} for r in leer_csv("mexico_vivo_programas.csv")]


def buscar_programa(texto: str) -> list[dict]:
    """Programas por program_id exacto ("generacion_viva") o por parte del nombre ("Generación Viva").

    El nombre se compara sin importar acentos ni mayúsculas.
    """
    todos = programas()
    exacto = [p for p in todos if p["program_id"] == texto.strip()]
    if exacto:
        return exacto
    buscado = normalizar(texto)
    return [p for p in todos if buscado in normalizar(p["nombre"])]


@lru_cache(maxsize=1)
def _parametros() -> dict[str, dict]:
    out = {}
    for r in leer_csv("parametrosProgramasFalsos.csv"):
        out[r["program_id"]] = {
            **{k: float(r[k]) for k in ("costo_por_escuela", "costo_por_alumno", "viaticos_por_escuela")},
            **{k: int(r[k]) for k in ("escuelas_por_facilitador_mes", "capacidad_escuelas_mes",
                                      "horas_por_escuela", "kits_por_escuela",
                                      "cupo_alumnos_por_escuela")},
            "program_id": r["program_id"], "modalidad": r["modalidad"],
            "requiere_internet": r["requiere_internet"].strip().lower() == "true",
            "niveles": [n.strip() for n in r["niveles"].split(",") if n.strip()], "aval": r["aval"]}
    return out


def parametros_programa(program_id: str) -> dict | None:
    """Parámetros operativos SIMULADOS de un programa, o None si la Fundación no los tiene registrados."""
    return _parametros().get(program_id)


def escenario_recursos(scenario_id: int) -> dict | None:
    """Recursos SIMULADOS de la Fundación en un escenario (presupuesto, facilitadores, horas, kits)."""
    for r in leer_csv("recursosFalsosFundacion.csv"):
        if int(r["scenario_id"]) == int(scenario_id):
            return {"scenario_id": int(r["scenario_id"]), "budget_mxn": int(r["budget_mxn"]),
                    "facilitators": int(r["facilitators"]), "available_hours": int(r["available_hours"]),
                    "available_kits": int(r["available_kits"])}
    return None
