"""Crea data/parametrosProgramasFalsos.csv: parámetros operativos SINTÉTICOS por programa.

México Vivo no publica costos, cupos ni requisitos operativos. El Experto los necesita para calcular
costo, personal, horas y kits de una intervención, así que se fijan aquí (valores fijos, sin azar).
Costos, cupos, niveles y aval son los mismos del escenario sintético de ProyectoFinal_IA_Agentica
(fundacion.db, semilla 42). horas_por_escuela y kits_por_escuela se agregan para compararse con
available_hours y available_kits de recursosFalsosFundacion.csv.

Sólo hay parámetros para los tres programas escolares con escenario; el resto de los programas
queda como INFORMACIÓN NO DISPONIBLE para el Experto.
Uso:  .venv/bin/python Scripts/GenParametrosFalsos.py
"""
import csv
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"

PARAMETROS = [
    {"program_id": "generacion_viva", "nombre": "Generación Viva", "modalidad": "presencial_escolar",
     "requiere_internet": False, "costo_por_escuela": 24590, "costo_por_alumno": 40,
     "viaticos_por_escuela": 4380, "escuelas_por_facilitador_mes": 2, "capacidad_escuelas_mes": 7,
     "horas_por_escuela": 8, "kits_por_escuela": 123, "niveles": "secundaria,bachillerato",
     "cupo_alumnos_por_escuela": 400, "aval": "dirección escolar"},
    {"program_id": "paress", "nombre": "PARESS (PARESS2030)", "modalidad": "mixta_formacion_y_digital",
     "requiere_internet": True, "costo_por_escuela": 24370, "costo_por_alumno": 90,
     "viaticos_por_escuela": 2110, "escuelas_por_facilitador_mes": 1, "capacidad_escuelas_mes": 6,
     "horas_por_escuela": 12, "kits_por_escuela": 65, "niveles": "secundaria,bachillerato",
     "cupo_alumnos_por_escuela": 250, "aval": "dirección escolar y un docente enlace"},
    {"program_id": "hablemos_de_sexo_y_amor", "nombre": "Hablemos de Sexo y Amor", "modalidad": "digital",
     "requiere_internet": True, "costo_por_escuela": 4690, "costo_por_alumno": 10,
     "viaticos_por_escuela": 0, "escuelas_por_facilitador_mes": 8, "capacidad_escuelas_mes": 18,
     "horas_por_escuela": 2, "kits_por_escuela": 10, "niveles": "secundaria,bachillerato",
     "cupo_alumnos_por_escuela": 1500, "aval": "dirección escolar"},
]

with open(DATA / "parametrosProgramasFalsos.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=[*PARAMETROS[0].keys(), "is_synthetic"])
    writer.writeheader()
    writer.writerows({**p, "is_synthetic": True} for p in PARAMETROS)
