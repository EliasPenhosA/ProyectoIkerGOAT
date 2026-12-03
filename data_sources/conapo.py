"""Indicadores CONAPO por municipio.

- datos_por_estado.csv: nacimientos de madres de 15 a 19 años y TEFA 2023 (versión limpia del Excel de CONAPO).
- imm_dp2_2015.csv: índice y grado de marginación municipal 2015 (columnas explicadas en diccionarioConapo.csv).
"""
from .base import leer_csv


def _clave(cve_mun: str) -> str:
    """Las claves de municipio tienen 5 dígitos: "1001" -> "01001"."""
    return str(cve_mun).strip().zfill(5)


def fecundidad_municipio(cve_mun: str) -> dict | None:
    """TEFA 2023 de un municipio, o None si la clave no existe."""
    clave = _clave(cve_mun)
    for r in leer_csv("datos_por_estado.csv"):
        if r["Clave del municipio"].zfill(5) == clave:
            return {
                "municipio": r["Municipio"],
                "estado": r["Entidad federativa"],
                "nacimientos_madres_15_19": r["Nacimientos en mujeres adolescentes de 15 a 19 años"],
                "mujeres_15_19": r["Mujeres de 15 a 19 años"],
                "tefa_2023": r["Tasa específica de fecundidad adolescente (TEFA)"],
                "nivel_tefa": r["Niveles TEFA"],
                "tefa_usa_valor_regional": r["TEFA usa valor regional"],
            }
    return None


def marginacion_municipio(cve_mun: str) -> dict | None:
    """Grado e índice de marginación 2015 de un municipio, o None si la clave no existe."""
    clave = _clave(cve_mun)
    for r in leer_csv("imm_dp2_2015.csv"):
        if r["CVE_MUN"].zfill(5) == clave:
            return {
                "poblacion_total": r["POB_TOT"],
                "grado_marginacion_2015": r["GM_2015"],
                "indice_marginacion_2015": r["IM_2015"],
                "pct_poblacion_localidades_menores_5000": r["PL_5000"],
            }
    return None
