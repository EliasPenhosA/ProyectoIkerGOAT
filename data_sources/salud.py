"""Servicios Amigables para adolescentes (Secretaría de Salud).

servicios_amigables.csv salió del PDF del directorio con pdfplumber, así que viene "sucio":
el encabezado se repite en cada página y los textos largos traen saltos de línea.
El archivo NO trae columna de estado; lo sacamos de los dos primeros dígitos del código postal.
El correo (r[7]) es de personas reales y se omite a propósito: nunca debe llegar al agente.
"""
import csv
from functools import lru_cache

from . import conapo
from .base import DATA_DIR, estado_canonico, mismo_estado, normalizar

# Primeros dos dígitos del código postal -> estado (rangos oficiales de SEPOMEX)
_RANGOS_CP = [
    (0, 16, "Ciudad de México"), (20, 20, "Aguascalientes"), (21, 22, "Baja California"),
    (23, 23, "Baja California Sur"), (24, 24, "Campeche"), (25, 27, "Coahuila"), (28, 28, "Colima"),
    (29, 30, "Chiapas"), (31, 33, "Chihuahua"), (34, 35, "Durango"), (36, 38, "Guanajuato"),
    (39, 41, "Guerrero"), (42, 43, "Hidalgo"), (44, 49, "Jalisco"), (50, 57, "México"),
    (58, 61, "Michoacán"), (62, 62, "Morelos"), (63, 63, "Nayarit"), (64, 67, "Nuevo León"),
    (68, 71, "Oaxaca"), (72, 75, "Puebla"), (76, 76, "Querétaro"), (77, 77, "Quintana Roo"),
    (78, 79, "San Luis Potosí"), (80, 82, "Sinaloa"), (83, 85, "Sonora"), (86, 86, "Tabasco"),
    (87, 89, "Tamaulipas"), (90, 90, "Tlaxcala"), (91, 96, "Veracruz"), (97, 97, "Yucatán"),
    (98, 99, "Zacatecas"),
]


def _estado_por_cp(cp: str) -> str:
    cp = "".join(c for c in cp if c.isdigit())
    if len(cp) < 4:
        return ""
    prefijo = int(cp.zfill(5)[:2])
    return next((est for ini, fin, est in _RANGOS_CP if ini <= prefijo <= fin), "")


def _limpia(texto: str) -> str:
    return " ".join(texto.split())


@lru_cache(maxsize=1)
def _servicios() -> list[dict]:
    servicios = []
    with open(DATA_DIR / "servicios_amigables.csv", newline="", encoding="utf-8-sig") as f:
        for r in csv.reader(f):
            # Las filas de datos tienen 10 columnas; se saltan los encabezados repetidos
            if len(r) != 10 or not r[0].strip() or r[0].startswith(("MUNICIPIO", "DATOS")):
                continue
            servicios.append({
                "municipio": _limpia(r[0]),
                "estado": _estado_por_cp(r[4]),
                "unidad": _limpia(r[1]),
                "direccion": f"{_limpia(r[2])}, {_limpia(r[3])}, CP {_limpia(r[4])}",
                "telefono": _limpia(r[5]),
                "responsable": _limpia(r[6]),
                "horario": f"{_limpia(r[9])}, {_limpia(r[8])}",
            })
    return servicios


@lru_cache(maxsize=1)
def _por_municipio() -> dict[str, list[dict]]:
    """{cve_mun: servicios}. El directorio no trae clave: se liga por (estado, nombre del municipio)
    contra CONAPO. Los nombres mal escritos en el directorio no se ligan (para eso está buscar_servicios)."""
    indice = {(m["estado"], normalizar(m["municipio"])): cve for cve, m in conapo.municipios().items()}
    out: dict[str, list[dict]] = {}
    for s in _servicios():
        cve = indice.get((estado_canonico(s["estado"]), normalizar(s["municipio"])))
        if cve:
            out.setdefault(cve, []).append(s)
    return out


def servicios_de_municipio(cve_mun: str) -> list[dict]:
    """Servicios amigables de un municipio por su clave INEGI de 5 dígitos (copias)."""
    return [dict(s) for s in _por_municipio().get(conapo.clave_municipio(cve_mun), [])]


def buscar_servicios(texto: str, estado: str = "") -> list[dict]:
    """Servicios cuyo municipio, unidad o dirección contienen el texto (sin importar acentos ni mayúsculas)."""
    buscado = normalizar(texto)
    return [dict(s) for s in _servicios()
            if mismo_estado(estado, estado_canonico(s["estado"]) or s["estado"])
            and any(buscado in normalizar(s[c]) for c in ("municipio", "unidad", "direccion"))]

# NOTA SOBRE LOS CORREOS
#
# Qué hace: _servicios() NO guarda el correo de cada servicio amigable (columna r[7] del CSV).
# Por eso ni canales_de_contacto ni el agente llegan a ver esas direcciones.
#
# Por qué: son correos de personas reales (responsables de unidades de salud). En el proyecto el
# envío es simulado (solo se escribe en la bitácora) y las escuelas usan correos sintéticos
# (@example.invalid). Si el agente viera estos correos, un "envío" de prueba parecería dirigido
# a una persona real.
#
# Cómo activarlo en la versión final (solo con autorización y con envío real controlado):
#   1. Aquí, en _servicios(), agregar al diccionario:
#          "correo": r[7].replace("\n", "").replace(" ", ""),
#   2. En AgentContactador/agent.py, en canales_de_contacto, dentro del bloque de
#      "servicio_amigable", cambiar  "correo": None  por  "correo": s["correo"] or None
#   3. En enviar_correo: hoy rechaza todo canal distinto de "escuela" y busca el correo con
#      sep.correo_escuela. Habría que aceptar "servicio_amigable" y tomar el destinatario del
#      servicio elegido. Actualizar también su docstring y la regla del prompt que dice
#      "Solo la escuela tiene correo".
#   4. Para mandar de verdad, sustituir la escritura en la bitácora por el envío real (SMTP o API)
#      y conservar la aprobación humana (require_confirmation) antes de enviar.