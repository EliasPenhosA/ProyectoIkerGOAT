"""Herramientas del EVALUADOR (dueño: Meyer) sobre datos públicos.

Misma lógica que el Evaluador de ProyectoFinal_IA_Agentica (evaluar_solicitud, ranking, percentil,
discrepancias), adaptada a los archivos de data/ de este repo (ver data/READMEOrigenDatos.md):

  - CONAPO   datos_por_estado.csv       TEFA 2023 por municipio, región y nivel TEFA        (REAL)
             imm_dp2_2015.csv           grado e índice de marginación 2015                  (REAL)
             NacNinias10a14.csv         nacimientos en niñas de 10 a 14 años, por estado    (REAL)
  - SEP      infoEscuelas.csv           formato 911: alumnos, docentes, turnos por escuela  (REAL)
  - Salud    servicios_amigables.csv    directorio de Servicios Amigables (cobertura de gobierno)

Diferencias con los datos del proyecto anterior (cambian los datos, no las reglas):
  - El formato 911 SÍ trae la matrícula, pero NO trae conectividad: internet y computadoras
    siempre son "desconocido" (None / -1), nunca "sin internet".
  - El directorio de Servicios Amigables ya es una tabla (antes era un PDF por RAG). Se liga al
    municipio por estado + nombre; los nombres mal escritos en el directorio no se ligan, por eso
    está buscar_centros_amigables (búsqueda por texto, mismo papel que el RAG del PDF) para confirmar.
  - Ningún dato de contacto de escuelas: los correos son del Contactador (mínimo privilegio).

Estas funciones se registran en mcp_evaluador/server.py y el Evaluador las consume por MCP.
Reglas: herramientas específicas, regresar poco (top N, columnas útiles), el código decide.
"""

import re
import unicodedata
from functools import lru_cache

from data_sources import salud
from data_sources.base import leer_csv, normalizar

FUENTES = ("CONAPO 2023 (fecundidad adolescente), CONAPO 2015 (marginación), SEP formato 911 "
           "(escuelas), Directorio de Servicios Amigables de la Secretaría de Salud (gobierno)")

# ------------------------------------------------------------------ estados
_ESTADOS = ["Aguascalientes", "Baja California Sur", "Baja California", "Campeche", "Chiapas",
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
    """Nombre corto del estado, igual al de la SEP ("Coahuila de Zaragoza" → "Coahuila",
    "Estado de México" → "México"); "" si no se reconoce."""
    n = normalizar(texto)
    if n in _ALIAS_ESTADO:
        return _ALIAS_ESTADO[n]
    return next((e for e in _ESTADOS if normalizar(e) == n), "")


def _mismo_estado(filtro: str, estado: str) -> bool:
    """Filtro de estado del usuario (vacío = todos). Acepta nombre corto, largo o parcial."""
    if not filtro:
        return True
    canon = estado_canonico(filtro)
    return estado == canon if canon else normalizar(filtro) in normalizar(estado)


def _numero(texto) -> float | None:
    try:
        return float(str(texto).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ tablas en memoria
@lru_cache(maxsize=1)
def _municipios() -> dict[str, dict]:
    """{cve_mun: municipio} con TEFA 2023 (CONAPO) y marginación 2015 (CONAPO)."""
    out: dict[str, dict] = {}
    for r in leer_csv("imm_dp2_2015.csv"):
        cve = r["CVE_MUN"].strip().zfill(5)
        out[cve] = {"cve_mun": cve, "municipio": r["NOM_MUN"], "estado": estado_canonico(r["NOM_ENT"]),
                    "region": None, "poblacion_15_19": None, "tef_adolescente": None,
                    "nivel_tefa": None, "tefa_usa_valor_regional": None,
                    "poblacion_total": int(_numero(r["POB_TOT"]) or 0) or None,
                    "indice_marginacion": _numero(r["IM_2015"]), "grado_marginacion": r["GM_2015"] or None}
    for r in leer_csv("datos_por_estado.csv"):
        cve = r["Clave del municipio"].strip().zfill(5)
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


@lru_cache(maxsize=1)
def _escuelas() -> dict[str, dict]:
    """{cct: escuela} del formato 911. Una escuela puede venir en varias filas (una por turno).

    alumnos > 0 = matrícula verificada; 0 = desconocida. Internet/computadoras: el 911 de este
    proyecto no los trae → None (desconocido).
    """
    por_cct: dict[str, list[dict]] = {}
    for r in leer_csv("infoEscuelas.csv"):
        por_cct.setdefault(r["clavecct"].strip().upper(), []).append(r)
    out = {}
    for cct, filas in por_cct.items():
        f = filas[0]
        out[cct] = {"cct": cct, "nombre": f["n_cct"], "nivel": normalizar(f["nivel"]),
                    "subnivel": f["subnivel"], "sostenimiento": f["control"],
                    "cve_mun": f["entidad"].zfill(2) + f["municipio"].zfill(3),
                    "localidad": f["n_localidad"],
                    "turnos": [x["n_turno"] for x in filas],
                    "alumnos": sum(int(_numero(x["insc_t"]) or 0) for x in filas),
                    "docentes": sum(int(_numero(x["tot_doc"]) or 0) for x in filas),
                    "tiene_internet": None, "tiene_computadoras": None}
    return out


@lru_cache(maxsize=1)
def _escuelas_por_mun() -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for e in _escuelas().values():
        out.setdefault(e["cve_mun"], []).append(e)
    for lista in out.values():
        lista.sort(key=lambda e: e["alumnos"], reverse=True)
    return out


@lru_cache(maxsize=1)
def _servicios_por_mun() -> dict[str, list[dict]]:
    """Servicios Amigables ligados a su cve_mun por (estado, nombre del municipio).

    El directorio no trae clave; el estado sale del código postal (data_sources.salud).
    """
    indice = {(m["estado"], normalizar(m["municipio"])): cve for cve, m in _municipios().items()}
    out: dict[str, list[dict]] = {}
    for s in salud._servicios():
        cve = indice.get((estado_canonico(s["estado"]), normalizar(s["municipio"])))
        if cve:
            out.setdefault(cve, []).append({
                "tipo": "Servicio Amigable", "nombre": s["unidad"],
                "institucion": "Secretaría de Salud", "localidad": s["municipio"],
                "fuente": "Directorio de Servicios Amigables (Secretaría de Salud)",
                "origen": "REAL"})
    return out


@lru_cache(maxsize=1)
def _embarazo_infantil() -> dict[str, dict]:
    """{cve_ent: último año} de nacimientos en niñas de 10 a 14 años (CONAPO/Salud, por estado)."""
    out: dict[str, dict] = {}
    for r in leer_csv("NacNinias10a14.csv"):
        cve, anio = r["cve_ent"].zfill(2), r["anio"][:4]
        if cve not in out or anio > out[cve]["anio"]:
            out[cve] = {"anio": anio, "estado": r["nom_ent"],
                        "nacimientos_10_14": int(_numero(r["nacajus_10_14"]) or 0),
                        "tasa_fecundidad_12_14": _numero(r["tasafec_12_14"])}
    return out


def _contexto_10_14(cve_mun: str) -> dict | None:
    """Embarazo infantil del ESTADO (no del municipio): contexto ENAPEA, no entra al puntaje."""
    e = _embarazo_infantil().get(cve_mun[:2])
    nac = _embarazo_infantil().get("00")
    if not e:
        return None
    return {**e, "nacional_mismo_anio": nac["tasa_fecundidad_12_14"] if nac else None,
            "nota": "Dato estatal (no municipal). Contexto para la meta ENAPEA de erradicar el "
                    "embarazo en niñas de 10 a 14 años; no se usa para ordenar municipios."}


def _servicios(cve_mun: str) -> list[dict]:
    return list(_servicios_por_mun().get(cve_mun, []))


def escuela(cct: str) -> dict | None:
    """Escuela del formato 911 por CCT (copia), o None. No es herramienta: la usa el Experto."""
    e = _escuelas().get(_normalizar_cct(cct))
    return dict(e) if e else None


def _clave(cve_mun: str) -> str:
    """Claves INEGI de 5 dígitos: "7008" → "07008"."""
    c = str(cve_mun or "").strip()
    return c.zfill(5) if c.isdigit() else c


# ------------------------------------------------------------------ municipios
def municipios_prioritarios(estado: str = "", top_n: int = 10) -> dict:
    """Lista los municipios con mayor tasa de fecundidad adolescente, con su marginación.

    Úsala para encontrar candidatos de intervención. Filtra por estado si el usuario lo pide.

    Args:
        estado: Nombre del estado (p. ej. "Chiapas"). Vacío = todo el país.
        top_n: Cuántos municipios regresar (máximo 25).

    Returns:
        dict con 'municipios': cve_mun, municipio, estado, tef_adolescente, grado_marginacion.
    """
    top_n = max(1, min(int(top_n), 25))
    filas = [m for m in _municipios().values()
             if m["tef_adolescente"] is not None and _mismo_estado(estado, m["estado"])]
    if not filas:
        return {"status": "vacio", "mensaje": f"No hay municipios para estado={estado!r}."}
    filas.sort(key=lambda m: m["tef_adolescente"], reverse=True)
    campos = ("cve_mun", "municipio", "estado", "region", "poblacion_15_19", "tef_adolescente",
              "nivel_tefa", "indice_marginacion", "grado_marginacion")
    return {"status": "ok", "municipios": [{k: m[k] for k in campos} for m in filas[:top_n]],
            "fuente": "CONAPO: TEFA 2023 e índice de marginación 2015"}


def perfil_municipio(cve_mun: str) -> dict:
    """Ficha de un municipio: fecundidad adolescente, marginación y resumen de sus escuelas.

    Args:
        cve_mun: Clave INEGI de 5 dígitos (entidad + municipio), p. ej. "07089".

    Returns:
        dict con los indicadores del municipio, conteos de escuelas por nivel y el contexto estatal
        de embarazo en niñas de 10 a 14 años.
    """
    cve = _clave(cve_mun)
    m = _municipios().get(cve)
    if not m:
        return {"status": "error", "mensaje": f"No existe el municipio {cve_mun!r}."}
    por_nivel: dict[str, dict] = {}
    for e in _escuelas_por_mun().get(cve, []):
        n = por_nivel.setdefault(e["nivel"], {"nivel": e["nivel"], "escuelas": 0, "alumnos": 0,
                                              "docentes": 0, "con_internet": None})
        n["escuelas"] += 1
        n["alumnos"] += e["alumnos"]
        n["docentes"] += e["docentes"]
    return {"status": "ok", "municipio": m, "escuelas_por_nivel": list(por_nivel.values()),
            "embarazo_infantil_estado": _contexto_10_14(cve),
            "nota_escuelas": "Sólo escuelas del formato 911 cargado. La SEP no trae conectividad "
                             "(con_internet = desconocido).",
            "fuente": FUENTES}


def escuelas_municipio(cve_mun: str, nivel: str = "secundaria", limite: int = 15) -> dict:
    """Escuelas de un municipio con sus características (para decidir programa o proponer alternativas).

    No regresa correos ni teléfonos: los datos de contacto son del Contactador (mínimo privilegio).

    Args:
        cve_mun: Clave INEGI de 5 dígitos.
        nivel: "secundaria", "bachillerato" o "" para todos.
        limite: Máximo de escuelas a regresar (máximo 30).

    Returns:
        dict con 'escuelas': cct, nombre, nivel, sostenimiento, localidad, alumnos, docentes,
        turnos, tiene_internet (None = la SEP no lo informa).
    """
    limite = max(1, min(int(limite), 30))
    niv = normalizar(nivel)
    filas = [_vista_escuela({k: e[k] for k in ("cct", "nombre", "nivel", "sostenimiento", "localidad",
                                               "alumnos", "docentes", "turnos", "tiene_internet",
                                               "tiene_computadoras")})
             for e in _escuelas_por_mun().get(_clave(cve_mun), []) if not niv or e["nivel"] == niv]
    return {"status": "ok" if filas else "vacio", "escuelas": filas[:limite]}


# ------------------------------------------------------------------ cobertura y priorización
NIVELES_OBJETIVO = ("secundaria", "bachillerato")
PESOS = {"necesidad_tef": 0.5, "marginacion": 0.3, "escuelas": 0.2}
PENALIZACION_COBERTURA = 0.35   # restar al puntaje si ya hay Servicio Amigable / programa de gobierno


def cobertura_gobierno(cve_mun: str) -> dict:
    """Servicios del GOBIERNO que ya existen en un municipio (Servicios Amigables para adolescentes).

    Úsala para no duplicar esfuerzos: México Vivo complementa al gobierno, no lo repite.
    Si no hay registros, confírmalo con buscar_centros_amigables (el directorio trae nombres de
    municipio mal escritos que no se pueden ligar a su clave).

    Args:
        cve_mun: Clave INEGI de 5 dígitos.

    Returns:
        dict con 'servicios' (tipo, nombre, institución, fuente) y 'tiene_cobertura' (bool).
    """
    cve = _clave(cve_mun)
    if cve not in _municipios():
        return {"status": "error", "mensaje": f"No existe el municipio {cve_mun!r}."}
    srv = _servicios(cve)
    return {"status": "ok", "cve_mun": cve, "tiene_cobertura": bool(srv), "servicios": srv,
            "nota": "Sin registros ligados a esta clave; confírmalo con buscar_centros_amigables."
                    if not srv else "Cita la fuente al reportarlo."}


def buscar_centros_amigables(consulta: str, estado: str = "", k: int = 5) -> dict:
    """Busca por texto en el directorio de Servicios Amigables (Secretaría de Salud).

    Úsala para CONFIRMAR la cobertura de gobierno cuando cobertura_gobierno no encuentra nada:
    busca en municipio, unidad y dirección, sin importar acentos ni mayúsculas. No regresa
    teléfonos, correos ni responsables (no los necesitas para evaluar).

    Args:
        consulta: Municipio, localidad o unidad, p. ej. "Ocosingo".
        estado: Estado para filtrar (vacío = todo el país).
        k: Máximo de resultados (máximo 20).

    Returns:
        dict con 'resultados': municipio, estado, unidad y dirección. Cita como
        [Directorio de Servicios Amigables, Secretaría de Salud].
    """
    buscado = normalizar(consulta)
    if len(buscado) < 3:
        return {"status": "error", "mensaje": "Da al menos 3 letras para buscar."}
    limite = max(1, min(int(k), 20))
    res = [{k: s[k] for k in ("municipio", "estado", "unidad", "direccion")}
           for s in salud._servicios()
           if _mismo_estado(estado, estado_canonico(s["estado"]) or s["estado"])
           and any(buscado in normalizar(s[c]) for c in ("municipio", "unidad", "direccion"))]
    return {"status": "ok" if res else "vacio", "total": len(res), "resultados": res[:limite],
            "fuente": "Directorio de Servicios Amigables (Secretaría de Salud)"}


def _resumen_escuelas(cve_mun: str) -> dict:
    esc = [e for e in _escuelas_por_mun().get(cve_mun, []) if e["nivel"] in NIVELES_OBJETIVO]
    r = {"n_escuelas": len(esc), "n_alumnos": sum(e["alumnos"] for e in esc),
         # El 911 de este proyecto no trae conectividad: -1 = desconocido (nunca "sin internet").
         "escuelas_con_internet": -1, "escuelas_con_computadoras": -1}
    r["alumnos_desconocidos"] = any(e["alumnos"] <= 0 for e in esc)
    return r


def _vista_escuela(e: dict) -> dict:
    """Escuela para mostrar: matrícula en 0 = desconocida → None; internet siempre desconocido."""
    if (e.get("alumnos") or 0) > 0:
        return e
    return {**e, "alumnos": None} if "alumnos" in e else e


GRADOS_MARGINACION = {"muy bajo": 0, "bajo": 1, "medio": 2, "alto": 3, "muy alto": 4}


def _grado(f: dict) -> int | None:
    """Grado de marginación como número (mayor = más marginado); None si no hay dato."""
    return GRADOS_MARGINACION.get(str(f.get("grado_marginacion") or "").strip().lower())


def _puntajes(filas: list[dict]) -> list[dict]:
    """Puntaje 0-1 calculado en Python (el LLM no inventa la priorización). Se normaliza dentro
    del conjunto de municipios evaluados."""
    def norm(vals):
        vals = [v for v in vals if v is not None]
        lo, hi = (min(vals), max(vals)) if vals else (0, 1)
        return lambda v: 0.0 if v is None or hi == lo else (v - lo) / (hi - lo)

    n_tef = norm([f["tef_adolescente"] for f in filas])
    # Marginación por GRADO (Muy bajo=0 … Muy alto=4), no por el índice crudo: el sentido del
    # índice cambia entre ediciones del IMM; el grado siempre significa lo mismo.
    n_mar = norm([_grado(f) for f in filas])
    n_esc = norm([min(f["n_escuelas"], 10) for f in filas])
    for f in filas:
        base = (PESOS["necesidad_tef"] * n_tef(f["tef_adolescente"])
                + PESOS["marginacion"] * n_mar(_grado(f))
                + PESOS["escuelas"] * n_esc(min(f["n_escuelas"], 10)))
        pen = PENALIZACION_COBERTURA if f["cobertura_gobierno"] else 0.0
        f["puntaje_prioridad"] = round(max(base - pen, 0.0), 3)
        f["desglose"] = {"tef": round(n_tef(f["tef_adolescente"]), 2),
                         "marginacion": round(n_mar(_grado(f)), 2),
                         "escuelas": round(n_esc(min(f["n_escuelas"], 10)), 2),
                         "penalizacion_cobertura": pen}
    return filas


def _fila_ranking(m: dict) -> dict:
    return {"cve_mun": m["cve_mun"], "municipio": m["municipio"], "estado": m["estado"],
            "tef_adolescente": m["tef_adolescente"], "indice_marginacion": m["indice_marginacion"],
            "grado_marginacion": m["grado_marginacion"],
            "n_escuelas": sum(1 for e in _escuelas_por_mun().get(m["cve_mun"], [])
                              if e["nivel"] in NIVELES_OBJETIVO),
            "cobertura_gobierno": len(_servicios(m["cve_mun"]))}


def municipios_sin_cobertura(estado: str = "", top_n: int = 5, incluir_cubiertos: bool = False) -> dict:
    """Ranking de municipios para intervenir: necesidad alta, sin cobertura del gobierno y con escuelas.

    Es la herramienta principal para PROPONER candidatos. Calcula un puntaje_prioridad (0-1):
    50 % tasa de fecundidad adolescente, 30 % marginación, 20 % escuelas secundaria/bachillerato,
    menos una penalización si ya hay Servicio Amigable de gobierno. Descarta municipios sin escuelas
    de nivel secundaria/bachillerato en el formato 911 cargado (no hay dónde implementar).

    Args:
        estado: Estado (p. ej. "Oaxaca"). Vacío = todo el país.
        top_n: Cuántos regresar (máximo 15).
        incluir_cubiertos: True para incluir también municipios con cobertura de gobierno.

    Returns:
        dict con 'municipios' ordenados por puntaje_prioridad, con desglose del puntaje.
    """
    top_n = max(1, min(int(top_n), 15))
    filas = [_fila_ranking(m) for m in _municipios().values() if _mismo_estado(estado, m["estado"])]
    if not filas:
        return {"status": "vacio", "mensaje": f"No hay municipios para estado={estado!r}."}
    descartados_sin_escuelas = sum(1 for f in filas if f["n_escuelas"] == 0)
    filas = _puntajes([f for f in filas if f["n_escuelas"] > 0])
    for f in filas:
        f["cobertura_gobierno"] = bool(f["cobertura_gobierno"])
    if not incluir_cubiertos:
        filas = [f for f in filas if not f["cobertura_gobierno"]]
    filas.sort(key=lambda f: f["puntaje_prioridad"], reverse=True)
    return {"status": "ok" if filas else "vacio", "municipios": filas[:top_n],
            "descartados_sin_escuelas": descartados_sin_escuelas,
            "criterio": "puntaje = 0.5·TEF + 0.3·marginación + 0.2·escuelas (normalizados) − 0.35 si hay cobertura"}


def comparar_municipios(cves: str) -> dict:
    """Compara de 2 a 5 municipios lado a lado (necesidad, cobertura, escuelas).

    Args:
        cves: Claves INEGI separadas por coma, p. ej. "07001,07005,20003".

    Returns:
        dict con 'comparacion' ordenada por puntaje_prioridad y 'no_encontrados'.
    """
    claves = [_clave(c) for c in cves.split(",") if c.strip()][:5]
    if len(claves) < 2:
        return {"status": "error", "mensaje": "Da al menos 2 claves separadas por coma."}
    filas, faltan = [], []
    for cve in claves:
        m = _municipios().get(cve)
        if not m:
            faltan.append(cve)
            continue
        f = {k: m[k] for k in ("cve_mun", "municipio", "estado", "tef_adolescente",
                               "indice_marginacion", "grado_marginacion")}
        f.update(_resumen_escuelas(cve))
        f["cobertura_gobierno"] = bool(_servicios(cve))
        filas.append(f)
    if len(filas) >= 2:
        filas = sorted(_puntajes(filas), key=lambda f: f["puntaje_prioridad"], reverse=True)
    return {"status": "ok" if filas else "error", "comparacion": filas, "no_encontrados": faltan}


def ficha_para_experto(cve_mun: str, cct: str = "") -> dict:
    """Resumen de un municipio en el formato EXACTO que necesita el Experto para auditar.

    Úsala para cada candidato final: regresa los argumentos de audit_proposal (n_escuelas,
    n_alumnos, escuelas_con_internet, programas_gobierno) para que el Experto no tenga que adivinar.

    Args:
        cve_mun: Clave INEGI de 5 dígitos.
        cct: CCT de la escuela que hizo la solicitud. Si se da, los conteos (n_escuelas=1,
            n_alumnos, escuelas_con_internet) son sólo de esa escuela. escuelas_con_internet = -1
            significa desconocido (la SEP no informa conectividad).

    Returns:
        dict con cve_mun, municipio, estado, tef_adolescente, grado_marginacion, n_escuelas,
        n_alumnos, escuelas_con_internet, programas_gobierno (texto) y escuelas_objetivo (cct).
    """
    cve = _clave(cve_mun)
    m = _municipios().get(cve)
    if not m:
        return {"status": "error", "mensaje": f"No existe el municipio {cve_mun!r}."}
    srv = _servicios(cve)
    campos = ("cct", "nombre", "nivel", "alumnos", "tiene_internet")
    if cct:
        e = _escuelas().get(_normalizar_cct(cct))
        if not e or e["cve_mun"] != cve:
            return {"status": "error",
                    "mensaje": f"La escuela {cct!r} no pertenece al municipio {cve_mun!r}."}
        con_911 = e["alumnos"] > 0
        resumen = {"n_escuelas": 1, "n_alumnos": e["alumnos"],
                   "escuelas_con_internet": -1, "escuelas_con_computadoras": -1,
                   "alumnos_desconocidos": not con_911}
        escuelas = [_vista_escuela({k: e[k] for k in campos})]
    else:
        resumen = _resumen_escuelas(cve)
        escuelas = [_vista_escuela({k: e[k] for k in campos})
                    for e in _escuelas_por_mun().get(cve, []) if e["nivel"] in NIVELES_OBJETIVO][:10]
    return {"status": "ok", "cve_mun": cve, "municipio": m["municipio"], "estado": m["estado"],
            "tef_adolescente": m["tef_adolescente"], "nivel_tefa": m["nivel_tefa"],
            "region": m["region"], "grado_marginacion": m["grado_marginacion"],
            **resumen,
            "programas_gobierno": "; ".join(f"{s['tipo']}: {s['nombre']} ({s['institucion']})"
                                            for s in srv),
            "escuelas_objetivo": escuelas,
            "embarazo_infantil_estado": _contexto_10_14(cve),
            "fuentes": FUENTES}


# ------------------------------------------------------------------ solicitudes de escuelas
# El proceso real de México Vivo: una escuela pide una jornada o taller de Generación Viva y hay que
# decidir si se atiende, con qué prioridad, o si se escala. Las reglas viven en funciones puras;
# evaluar_solicitud sólo consulta los datos y delega la decisión.

# Subtipo del CCT (posiciones 4-5) → nivel. Sólo subtipos 100 % de un nivel ("BA" y "MS" son mixtos).
TIPOS_CCT = {
    **dict.fromkeys(("ES", "ST", "TV", "SC", "BS"), "secundaria"),
    **dict.fromkeys(("BH", "CB", "CT", "ET", "PT", "TA", "TC", "TH", "TK"), "bachillerato"),
    **dict.fromkeys(("PR", "PB"), "primaria"),
    **dict.fromkeys(("JN", "CC", "NM"), "preescolar"),
    **dict.fromkeys(("DI", "EI", "IN"), "inicial"),
    **dict.fromkeys(("SU", "NL"), "superior"),
    "ML": "educación especial (CAM)",
    **dict.fromkeys(("BT", "IC"), "formación para el trabajo"),
}
_FORMATO_CCT = re.compile(r"^\d{2}[A-Z]{3}\d{4}[A-Z]$")
UMBRALES_PRIORIDAD = (("alta", 2 / 3), ("media", 1 / 3))   # percentil nacional de necesidad
_UN_ESCALON_ABAJO = {"alta": "media", "media": "baja", "baja": "baja"}   # si ya hay cobertura
TOLERANCIA_ALUMNOS = 0.5      # diferencia relativa a partir de la cual el dato declarado no cuadra
_SINONIMOS_NIVEL = (("secu", "secundaria"),                 # secundaria, telesecundaria, "secu."
                    *((k, "bachillerato") for k in ("bachiller", "prepa", "media superior",
                                                    "medio superior", "conalep", "cbt", "cetis",
                                                    "cecyt", "cobach")),
                    ("primaria", "primaria"), ("preescolar", "preescolar"),
                    ("kinder", "preescolar"))


def _sin_acentos(texto: str) -> str:
    t = unicodedata.normalize("NFKD", str(texto or "").strip().lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def _normalizar_cct(cct: str) -> str:
    """CCT tal como lo escribió alguien → mayúsculas, sin espacios ni guiones."""
    return re.sub(r"[\s-]+", "", str(cct or "")).upper()


def _nivel_por_cct(cct: str) -> str | None:
    """Nivel educativo leído del propio CCT; None si el formato no es oficial o el subtipo es mixto."""
    cct = _normalizar_cct(cct)
    return TIPOS_CCT.get(cct[3:5]) if _FORMATO_CCT.match(cct) else None


def _texto_simple(texto: str) -> str:
    """Minúsculas, sin acentos, sólo letras/dígitos separados por un espacio."""
    return re.sub(r"[^a-z0-9]+", " ", _sin_acentos(texto)).strip()


def _normalizar_nivel(texto: str) -> str:
    """Nivel declarado ("Secundaria Técnica", "CONALEP"…) → nivel canónico.

    Un nivel no reconocido regresa "" (no se compara): mejor no escalar que escalar en falso."""
    t = _texto_simple(texto)
    for clave, nivel in _SINONIMOS_NIVEL:
        if clave in t:
            return nivel
    return ""


def _comparar_declarado(escuela: dict, cve_mun_declarado: str, nivel_declarado: str,
                        alumnos_declarados: int, internet_declarado: str,
                        nombre_municipio: str = "") -> list[str]:
    """Contradicciones entre lo que declara la escuela y la SEP (un mensaje por cada una).

    Alumnos sólo se compara si la SEP trae la matrícula (alumnos > 0). Internet sólo si la SEP lo
    informa (tiene_internet no es None): en el 911 de este proyecto nunca viene, así que lo que
    declare la escuela sobre internet no se puede contradecir (se reporta como no verificable).
    El municipio puede venir como clave (con o sin el cero inicial) o como nombre.
    """
    msgs = []
    cve = str(cve_mun_declarado or "").strip()
    if re.fullmatch(r"\d{4,5}", cve):
        if cve.zfill(5) != escuela["cve_mun"]:
            msgs.append(f"Municipio declarado {cve} ≠ SEP {escuela['cve_mun']}.")
    elif cve and nombre_municipio:
        dicho, sep = _texto_simple(cve), _texto_simple(nombre_municipio)
        if dicho != sep and dicho not in sep and sep not in dicho:
            msgs.append(f"Municipio declarado '{cve}' ≠ SEP {nombre_municipio} ({escuela['cve_mun']}).")
    nivel = _normalizar_nivel(nivel_declarado)
    if nivel and nivel != escuela["nivel"]:
        msgs.append(f"Nivel declarado '{nivel_declarado}' ≠ SEP '{escuela['nivel']}'.")
    sep_alumnos = escuela.get("alumnos") or 0
    if sep_alumnos > 0:
        declarados = int(alumnos_declarados)
        if declarados >= 0 and abs(declarados - sep_alumnos) > TOLERANCIA_ALUMNOS * sep_alumnos:
            msgs.append(f"Alumnos declarados {declarados} ≠ SEP {sep_alumnos}.")
    if escuela.get("tiene_internet") is not None:
        inet = _sin_acentos(internet_declarado)
        if inet in ("si", "no") and (inet == "si") != bool(escuela["tiene_internet"]):
            sep_inet = "con internet" if escuela["tiene_internet"] else "sin internet"
            msgs.append(f"Internet declarado '{internet_declarado}' ≠ SEP ({sep_inet}).")
    return msgs


def _clasificar(escuela: dict, municipio: dict | None, percentil: float | None,
                servicios: list[dict], discrepancias: list[str]) -> dict:
    """Decisión sobre una solicitud de una escuela que SÍ está en el catálogo. Primera regla que aplica:
    1. nivel fuera de secundaria/bachillerato → FUERA_DE_ALCANCE
    2. dato declarado que contradice a la SEP → DISCREPANCIA (escalar a un humano)
    3. municipio sin tasa de fecundidad adolescente → REQUIERE_INFORMACION
    4. ATENDER con prioridad según el percentil nacional de necesidad (alta / media / baja);
       si ya hay servicio de gobierno, baja UN escalón (complementar, no duplicar)
    """
    if escuela["nivel"] not in NIVELES_OBJETIVO:
        return {"veredicto": "FUERA_DE_ALCANCE", "prioridad": None,
                "motivos": [f"Nivel '{escuela['nivel']}': Generación Viva es para secundaria y bachillerato."]}
    if discrepancias:
        return {"veredicto": "DISCREPANCIA", "prioridad": None,
                "motivos": [*discrepancias,
                            "Escalar a un humano: confirmar con la escuela; no usar la cifra declarada."]}
    if not municipio or municipio.get("tef_adolescente") is None:
        return {"veredicto": "REQUIERE_INFORMACION", "prioridad": None,
                "motivos": ["El municipio no tiene tasa de fecundidad adolescente (CONAPO); "
                            "no se puede medir la necesidad."]}
    prioridad = next((p for p, umbral in UMBRALES_PRIORIDAD if percentil is not None and percentil >= umbral),
                     "baja")
    motivos = [f"Necesidad del municipio en el percentil "
               f"{round(percentil, 2) if percentil is not None else 'desconocido'} nacional "
               "(fecundidad adolescente, marginación, escuelas)."]
    if servicios:
        prioridad = _UN_ESCALON_ABAJO[prioridad]
        motivos += [f"Complementar, no duplicar: ya existe {s['tipo']}: {s['nombre']} "
                    f"({s['institucion']}); la prioridad baja un escalón." for s in servicios[:3]]
        if len(servicios) > 3:
            motivos.append(f"… y {len(servicios) - 3} servicios de gobierno más en el municipio.")
    return {"veredicto": "ATENDER", "prioridad": prioridad, "motivos": motivos}


@lru_cache(maxsize=1)
def _percentiles() -> dict[str, float]:
    """{cve_mun: percentil NACIONAL (0-1)} del puntaje de necesidad, sin penalización por cobertura.

    El universo son los municipios con escuelas secundaria/bachillerato y tasa de fecundidad. La
    cobertura de gobierno NO se resta aquí: la maneja la regla 4 de _clasificar (no contarla dos
    veces). Es nacional porque el equipo de educadores es uno solo para todo el país.
    """
    filas = [{**_fila_ranking(m), "cobertura_gobierno": False}
             for m in _municipios().values() if m["tef_adolescente"] is not None]
    filas = _puntajes([f for f in filas if f["n_escuelas"] > 0])
    if len(filas) == 1:
        return {filas[0]["cve_mun"]: 1.0}
    puntajes = sorted(f["puntaje_prioridad"] for f in filas)
    out = {}
    for f in filas:   # cuántos tienen un puntaje estrictamente menor (búsqueda binaria)
        lo, hi = 0, len(puntajes)
        while lo < hi:
            mid = (lo + hi) // 2
            if puntajes[mid] < f["puntaje_prioridad"]:
                lo = mid + 1
            else:
                hi = mid
        out[f["cve_mun"]] = lo / (len(filas) - 1)     # sin redondear: se compara con los umbrales
    return out


def _percentil_necesidad(cve_mun: str) -> float | None:
    return _percentiles().get(cve_mun)


_SIGUIENTE_PASO = {
    "ATENDER": "ficha_para_experto(cve_mun, cct)",
    "DISCREPANCIA": "Escalar a un humano antes de proponer",
    "REQUIERE_INFORMACION": "Pedir a la escuela el dato faltante",
    "FUERA_DE_ALCANCE": "Responder que Generación Viva es para secundaria y bachillerato",
}


def evaluar_solicitud(cct: str, cve_mun_declarado: str = "", nivel_declarado: str = "",
                      alumnos_declarados: int = -1, internet_declarado: str = "") -> dict:
    """Decide si conviene atender la solicitud de una escuela (jornada o taller de Generación Viva).

    Úsala siempre que una escuela pida una jornada o taller. La decisión la calcula el código, no la
    cambies. Reglas, en orden (aplica la primera):
      - Escuela de primaria, preescolar u otro nivel → FUERA_DE_ALCANCE.
      - CCT que no está en el formato 911 cargado o con formato inválido → REQUIERE_INFORMACION.
      - Lo que declara la escuela (municipio, nivel, alumnos) contradice a la SEP →
        DISCREPANCIA: escalar a un humano, no usar la cifra declarada.
      - Municipio sin tasa de fecundidad adolescente → REQUIERE_INFORMACION.
      - Si no, ATENDER con prioridad alta / media / baja según el percentil nacional de necesidad;
        si ya hay Servicio Amigable de gobierno, la prioridad baja un escalón
        (complementar, no duplicar).

    Args:
        cct: Clave de centro de trabajo SEP de la escuela, p. ej. "07DES0001A".
        cve_mun_declarado: Clave INEGI de 5 dígitos (o nombre) que dice la escuela ("" si no la dijo).
        nivel_declarado: Nivel que dice la escuela ("secundaria", "prepa"…; "" si no lo dijo).
        alumnos_declarados: Alumnos que dice tener (-1 si no lo dijo).
        internet_declarado: "si" / "no" si dice tener internet ("" si no lo dijo). La SEP no lo
            informa: no se puede verificar.

    Returns:
        dict con veredicto (ATENDER | DISCREPANCIA | REQUIERE_INFORMACION | FUERA_DE_ALCANCE),
        prioridad (alta/media/baja o None), motivos, escuela, municipio, percentil_necesidad,
        cobertura_gobierno, datos_911 (False = matrícula no verificable) y siguiente_paso.
    """
    clave = _normalizar_cct(cct)
    if not clave:
        return {"status": "error", "mensaje": "Falta el CCT de la escuela."}
    base = {"status": "ok", "cct": clave, "escuela": None, "municipio": None,
            "percentil_necesidad": None, "cobertura_gobierno": [], "datos_911": False,
            "fuentes": FUENTES}
    e = _escuelas().get(clave)
    if not e:
        nivel = _nivel_por_cct(clave)
        if nivel and nivel not in NIVELES_OBJETIVO:
            dec = {"veredicto": "FUERA_DE_ALCANCE", "prioridad": None,
                   "motivos": [f"El CCT corresponde a {nivel}: Generación Viva es para secundaria y "
                               "bachillerato."]}
        elif _FORMATO_CCT.match(clave):
            dec = {"veredicto": "REQUIERE_INFORMACION", "prioridad": None,
                   "motivos": ["La escuela no está en el formato 911 cargado; pedir a la escuela su "
                               "municipio y matrícula."]}
        else:
            dec = {"veredicto": "REQUIERE_INFORMACION", "prioridad": None,
                   "motivos": ["Formato de CCT inválido; pedir a la escuela su clave correcta."]}
        return {**base, **dec, "siguiente_paso": _SIGUIENTE_PASO[dec["veredicto"]]}

    escuela = {k: e[k] for k in ("cct", "nombre", "nivel", "sostenimiento", "cve_mun", "localidad",
                                 "alumnos", "docentes", "tiene_internet")}
    m = _municipios().get(escuela["cve_mun"])
    municipio = ({k: m[k] for k in ("cve_mun", "municipio", "estado", "tef_adolescente",
                                    "grado_marginacion")} if m else None)
    servicios = _servicios(escuela["cve_mun"])
    percentil = _percentil_necesidad(escuela["cve_mun"])
    discrepancias = _comparar_declarado(escuela, cve_mun_declarado, nivel_declarado,
                                        alumnos_declarados, internet_declarado,
                                        municipio["municipio"] if municipio else "")
    dec = _clasificar(escuela, municipio, percentil, servicios, discrepancias)
    datos_911 = escuela["alumnos"] > 0
    if not datos_911:
        dec["motivos"].append("Matrícula no verificable (el formato 911 trae 0 alumnos).")
    if _sin_acentos(internet_declarado) in ("si", "no"):
        dec["motivos"].append(f"Internet declarado '{internet_declarado}': no verificable (la SEP no "
                              "informa conectividad).")
    return {**base, **dec, "escuela": _vista_escuela(escuela), "municipio": municipio,
            "percentil_necesidad": round(percentil, 2) if percentil is not None else None,
            "cobertura_gobierno": servicios,
            "datos_911": datos_911, "siguiente_paso": _SIGUIENTE_PASO[dec["veredicto"]]}


ORDEN_VEREDICTO = {"ATENDER": 0, "DISCREPANCIA": 1, "REQUIERE_INFORMACION": 2, "FUERA_DE_ALCANCE": 3}
ORDEN_PRIORIDAD = {"alta": 0, "media": 1, "baja": 2, None: 3}
MAX_SOLICITUDES = 10


def priorizar_solicitudes(ccts: str) -> dict:
    """Ordena una cola de solicitudes de escuelas (de la más a la menos conveniente de atender).

    Evalúa cada CCT con las mismas reglas de evaluar_solicitud y ordena: primero ATENDER (alta, media,
    baja; en empate va primero la escuela SIN cobertura de gobierno y luego la de mayor necesidad),
    después DISCREPANCIA, REQUIERE_INFORMACION y FUERA_DE_ALCANCE. NO asigna cupo de educadores:
    ordena la cola y la decisión final es humana.

    Args:
        ccts: CCTs separados por coma, punto y coma o salto de línea, p. ej. "07DES0001A, 20DTV0123K"
            (máximo 10; se quitan repetidos).

    Returns:
        dict con 'solicitudes' ordenadas (cct, veredicto, prioridad, cve_mun, municipio,
        percentil_necesidad, cobertura, motivos), 'resumen' (conteo por veredicto) y 'omitidas'.
    """
    partes = re.split(r"[,;\n]+", str(ccts or ""))
    claves = list(dict.fromkeys(c for c in (_normalizar_cct(x) for x in partes) if c))
    if not claves:
        return {"status": "error", "mensaje": "Da al menos un CCT (separados por coma)."}
    claves, omitidas = claves[:MAX_SOLICITUDES], claves[MAX_SOLICITUDES:]
    filas = []
    for clave in claves:
        r = evaluar_solicitud(clave)
        mun = r["municipio"] or {}
        filas.append({"cct": r["cct"], "veredicto": r["veredicto"], "prioridad": r["prioridad"],
                      "cve_mun": mun.get("cve_mun"), "municipio": mun.get("municipio"),
                      "percentil_necesidad": r["percentil_necesidad"],
                      "cobertura": bool(r["cobertura_gobierno"]), "motivos": r["motivos"]})
    filas.sort(key=lambda f: (ORDEN_VEREDICTO[f["veredicto"]], ORDEN_PRIORIDAD[f["prioridad"]],
                              f["cobertura"], -(f["percentil_necesidad"] or 0)))
    resumen: dict[str, int] = {}
    for f in filas:
        resumen[f["veredicto"]] = resumen.get(f["veredicto"], 0) + 1
    return {"status": "ok", "solicitudes": filas, "resumen": resumen, "omitidas": omitidas}

