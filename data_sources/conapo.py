"""Indicadores CONAPO por municipio y por estado.

- datos_por_estado.csv: TEFA 2023 por municipio (versión limpia de Fecundidad_TEFA_NAC_2023_EV.csv,
  el Excel original de CONAPO: mismos 2,475 municipios).
- imm_dp2_2015.csv: índice y grado de marginación municipal 2015 (columnas explicadas en diccionarioConapo.csv).
- NacNinias10a14.csv: nacimientos en niñas de 10 a 14 años, por estado (meta ENAPEA de erradicarlos).
"""
from functools import lru_cache

from .base import estado_canonico, leer_csv

# TEFA nacional 2023 según la ENADID (nota 4 de Fecundidad_TEFA_NAC_2023_EV.csv). Es la referencia
# del nivel "Debajo del valor nacional": sirve para decir si un municipio está arriba o abajo del país.
TEFA_NACIONAL_2023 = 50.62


def clave_municipio(cve_mun: str) -> str:
    """Las claves INEGI de municipio tienen 5 dígitos: "7008" -> "07008"."""
    c = str(cve_mun or "").strip()
    return c.zfill(5) if c.isdigit() else c


def _numero(texto) -> float | None:
    try:
        return float(str(texto).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


@lru_cache(maxsize=1)
def municipios() -> dict[str, dict]:
    """{cve_mun: municipio} con la TEFA 2023 y la marginación 2015 unidas por clave.

    Un municipio puede venir solo en uno de los dos archivos: lo que falta queda en None.
    """
    out: dict[str, dict] = {}
    for r in leer_csv("imm_dp2_2015.csv"):
        cve = clave_municipio(r["CVE_MUN"])
        out[cve] = {"cve_mun": cve, "municipio": r["NOM_MUN"], "estado": estado_canonico(r["NOM_ENT"]),
                    "region": None, "poblacion_15_19": None, "tef_adolescente": None,
                    "nivel_tefa": None, "tefa_usa_valor_regional": None,
                    "poblacion_total": int(_numero(r["POB_TOT"]) or 0) or None,
                    "indice_marginacion": _numero(r["IM_2015"]), "grado_marginacion": r["GM_2015"] or None}
    for r in leer_csv("datos_por_estado.csv"):
        cve = clave_municipio(r["Clave del municipio"])
        m = out.setdefault(cve, {"cve_mun": cve, "municipio": r["Municipio"],
                                 "estado": estado_canonico(r["Entidad federativa"]),
                                 "poblacion_total": None, "indice_marginacion": None,
                                 "grado_marginacion": None})
        poblacion = _numero(r["Mujeres de 15 a 19 años"])
        m.update({"region": r["Región"] or None,
                  "poblacion_15_19": int(poblacion) if poblacion is not None else None,
                  "tef_adolescente": _numero(r["Tasa específica de fecundidad adolescente (TEFA)"]),
                  "nivel_tefa": r["Niveles TEFA"] or None,
                  "tefa_usa_valor_regional": r["TEFA usa valor regional"] or None})
    return out


def municipio(cve_mun: str) -> dict | None:
    """Indicadores de un municipio (copia), o None si la clave no existe."""
    m = municipios().get(clave_municipio(cve_mun))
    return dict(m) if m else None


@lru_cache(maxsize=1)
def _embarazo_infantil() -> dict[str, dict]:
    """{cve_ent: último año disponible}. La clave "00" es el total nacional."""
    out: dict[str, dict] = {}
    for r in leer_csv("NacNinias10a14.csv"):
        cve, anio = r["cve_ent"].zfill(2), r["anio"][:4]
        if cve not in out or anio > out[cve]["anio"]:
            out[cve] = {"anio": anio, "estado": r["nom_ent"],
                        "nacimientos_10_14": int(_numero(r["nacajus_10_14"]) or 0),
                        "tasa_fecundidad_12_14": _numero(r["tasafec_12_14"])}
    return out


def embarazo_infantil_estado(cve_mun: str) -> dict | None:
    """Nacimientos en niñas de 10 a 14 años del ESTADO del municipio, con la tasa nacional del mismo año."""
    estado = _embarazo_infantil().get(clave_municipio(cve_mun)[:2])
    if not estado:
        return None
    nacional = _embarazo_infantil().get("00")
    return {**estado, "nacional_mismo_anio": nacional["tasa_fecundidad_12_14"] if nacional else None}
