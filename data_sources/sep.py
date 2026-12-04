"""Escuelas (SEP) y sus contactos.

- infoEscuelas.csv: formato 911 (alumnos, docentes, turnos). Es el universo de escuelas con las que
  el sistema puede trabajar: ~4 mil escuelas, casi todas secundarias. Una escuela puede venir en
  varias filas, una por turno.
- contactosFalsosFundacion.csv: correo SINTÉTICO de cada escuela (@example.invalid), generado con
  Scripts/GenContactosFalsos.py para no escribirle nunca a una escuela real.
- cnct2026.csv: catálogo oficial de centros de trabajo (366 mil filas, ~200 MB). De aquí salen el
  domicilio, si es rural o urbana, quién la opera y su supervisión de zona / jefatura de sector.
"""
import csv
import re
from functools import lru_cache

from .base import DATA_DIR, leer_csv, normalizar

# Columnas de cnct2026.csv que sí usamos (guardar las 38 de 366 mil filas gastaría mucha memoria)
_COLUMNAS_CNCT = {
    "cv_cct": "cct",
    "c_nombre": "nombre",
    "c_tipo": "tipo",
    "inmueble_c_vialidad_principal": "calle",
    "inmueble_n_extnum": "numero",
    "inmueble_c_nom_asen": "colonia",
    "inmueble_cv_codigo_postal": "codigo_postal",
    "inmueble_c_nom_loc": "localidad",
    "inmueble_c_nom_mun": "municipio",
    "inmueble_c_nom_ent": "estado",
    "inmueble_c_nom_ambito": "ambito",
    "sostenimiento_c_control": "control",
    "depoperativa_c_dependencian2": "dependencia_1",
    "depoperativa_c_dependencian3": "dependencia_2",
    "depoperativa_c_dependencian4": "dependencia_3",
    "supervision_cv_cct": "supervision_cct",
    "jefsec_cv_cct": "jefatura_cct",
}
_TIPOS_AUTORIDAD = {"supervision de zona de educacion", "jefatura de sector"}


def normalizar_cct(cct: str) -> str:
    """CCT tal como la escribió alguien -> mayúsculas, sin espacios ni guiones (" 07dst-0038o" -> "07DST0038O")."""
    return re.sub(r"[\s-]+", "", str(cct or "")).upper()


def _resumir_turnos(filas: list[dict]) -> dict:
    """Junta las filas de una misma escuela (una por turno) en un solo registro."""
    f = filas[0]
    return {
        "cct": normalizar_cct(f["clavecct"]),
        "nombre": f["n_cct"],
        "nivel": normalizar(f["nivel"]),
        "subnivel": f["subnivel"],
        "control": f["control"],
        "cve_mun": f["entidad"].zfill(2) + f["municipio"].zfill(3),
        "municipio": f["n_municipi"],
        "estado": f["n_entidad"],
        "localidad": f["n_localidad"],
        "turnos": [x["n_turno"] for x in filas],
        "alumnos": sum(int(x["insc_t"] or 0) for x in filas),
        "alumnas": sum(int(x["muj_t"] or 0) for x in filas),
        "docentes": sum(int(x["tot_doc"] or 0) for x in filas),
    }


@lru_cache(maxsize=1)
def _escuelas() -> dict[str, dict]:
    """{cct: resumen} de todas las escuelas de infoEscuelas.csv."""
    por_cct: dict[str, list[dict]] = {}
    for r in leer_csv("infoEscuelas.csv"):
        por_cct.setdefault(normalizar_cct(r["clavecct"]), []).append(r)
    return {cct: _resumir_turnos(filas) for cct, filas in por_cct.items()}


@lru_cache(maxsize=1)
def _por_municipio() -> dict[str, list[dict]]:
    """{cve_mun: escuelas}, de la de más alumnos a la de menos."""
    out: dict[str, list[dict]] = {}
    for e in _escuelas().values():
        out.setdefault(e["cve_mun"], []).append(e)
    for lista in out.values():
        lista.sort(key=lambda e: e["alumnos"], reverse=True)
    return out


@lru_cache(maxsize=1)
def _correos() -> dict[str, str]:
    """{cct: correo sintético}."""
    return {r["cct"]: r["email"] for r in leer_csv("contactosFalsosFundacion.csv")}


@lru_cache(maxsize=1)
def _cnct() -> dict[str, dict]:
    """Una sola pasada por cnct2026.csv (tarda unos segundos la primera vez).

    Se quedan solo las escuelas de infoEscuelas.csv y las supervisiones de zona / jefaturas de
    sector, que son las autoridades educativas a las que se les puede pedir apoyo para entrar.
    """
    escuelas = set(_escuelas())
    guardadas = {}
    with open(DATA_DIR / "cnct2026.csv", newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["cv_cct"] in escuelas or r["c_tipo"] in _TIPOS_AUTORIDAD:
                guardadas[r["cv_cct"]] = {nuevo: r[viejo] for viejo, nuevo in _COLUMNAS_CNCT.items()}
    return guardadas


def correo_escuela(cct: str) -> str | None:
    """Correo (sintético) de la escuela, o None si no tiene."""
    return _correos().get(normalizar_cct(cct))


def catalogo_cct(cct: str) -> dict | None:
    """Fila de cnct2026.csv (columnas renombradas) de una escuela o autoridad educativa."""
    return _cnct().get(normalizar_cct(cct))


def escuelas_de_municipio(municipio: str, estado: str = "", nivel: str = "") -> list[dict]:
    """Escuelas de infoEscuelas.csv en un municipio (nombre sin importar acentos ni mayúsculas)."""
    mun, est, niv = normalizar(municipio), normalizar(estado), normalizar(nivel)
    return [
        e for e in _escuelas().values()
        if normalizar(e["municipio"]) == mun
        and (not est or normalizar(e["estado"]) == est)
        and (not niv or normalizar(e["nivel"]) == niv)
    ]


def escuelas_por_clave(cve_mun: str, nivel: str = "") -> list[dict]:
    """Escuelas de un municipio por su clave INEGI de 5 dígitos (copias), de la más grande a la más chica."""
    niv = normalizar(nivel)
    return [dict(e) for e in _por_municipio().get(str(cve_mun).strip().zfill(5), [])
            if not niv or e["nivel"] == niv]


def escuela(cct: str) -> dict | None:
    """Resumen de una escuela de infoEscuelas.csv (alumnos, docentes, turnos) (copia), o None."""
    e = _escuelas().get(normalizar_cct(cct))
    return dict(e) if e else None
