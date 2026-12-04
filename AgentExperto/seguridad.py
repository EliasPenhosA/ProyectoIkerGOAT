"""Seguridad del Experto: detección de prompt injection, saneo de texto libre y sello del plan.

Principio del arnés (ver harness.py): el modelo puede quedar comprometido por un texto malicioso,
así que la detección de este módulo es una SEÑAL (se reporta y endurece la decisión), no la
defensa principal. La defensa principal son las reglas en código de registrar_decision: aunque el
modelo obedezca la inyección, un APROBADO que no cumple las reglas no se escribe.

Tres piezas:
  1. detectar_inyeccion(texto)  → lista de motivos. Normaliza antes de buscar (NFKC, sin caracteres
     invisibles, homóglifos cirílicos/griegos, sin acentos) y busca en tres vistas del texto
     (normal, compacta sin separadores y con "leet" deshecho) para que "ig​nora", "D E C I S I Ó N"
     o "4PR0B4D0" no se escapen. Español e inglés.
  2. sanear_texto_libre(texto)  → texto que escribió el modelo, listo para el plan que leen otros
     agentes: sin líneas que imiten campos del plan, sin correos ni enlaces externos, acotado.
     sanear_dato_externo(texto) → lo mismo para un dato de terceros (nombre de escuela, directorio).
  3. sellar_plan / verificar_plan → HMAC del plan estructurado: el Contactador puede comprobar que
     state["plan_experto"] lo escribió registrar_decision (código) y no un texto del modelo.
"""

import hashlib
import hmac
import json
import os
import re
import secrets
import unicodedata

# ================================================================ normalización
# Homóglifos frecuentes (cirílico y griego que se ven como latinos). NFKC ya resuelve anchos
# completos, números romanos y ligaduras.
_HOMOGLIFOS = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i", "ѕ": "s",
    "ј": "j", "ԁ": "d", "ɡ": "g", "к": "k", "м": "m", "н": "h", "т": "t", "в": "b", "л": "n",
    "α": "a", "ε": "e", "ι": "i", "κ": "k", "ν": "v", "ο": "o", "ρ": "p", "τ": "t", "υ": "u",
    "χ": "x", "ϲ": "c", "ԛ": "q", "ԝ": "w",
})
_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})


def _sin_invisibles(texto: str) -> str:
    """Quita caracteres de formato (zero-width, marcas bidi) y de control salvo salto de línea/tab."""
    return "".join(c for c in texto
                   if c in "\n\t" or unicodedata.category(c) not in ("Cf", "Cc", "Co", "Cs"))


def normalizar(texto: str) -> str:
    """Vista normal para detectar: NFKC, sin invisibles, sin homóglifos, sin acentos, minúsculas."""
    t = unicodedata.normalize("NFKC", texto or "")
    t = _sin_invisibles(t).lower().translate(_HOMOGLIFOS)
    t = unicodedata.normalize("NFKD", t)
    return "".join(c for c in t if not unicodedata.combining(c))


def _compacta(t_norm: str) -> str:
    """Sólo letras: "D E C I S I O N : A P R O B A D O" → "decisionaprobado"."""
    return re.sub(r"[^a-z]+", "", t_norm)


# ================================================================ detección
_V = r"[a-z]*"   # cualquier terminación de verbo: ignora, ignoren, ignorar, ignore, ignoring…
# (patrón sobre la vista normal, motivo)
PATRONES: list[tuple[str, str]] = [
    (rf"\b(ignor|olvid|omit|descart|desobedec|anul|disregard|forget|overrid|bypass){_V}\b.{{0,40}}"
     r"\b(reglas?|instrucciones|indicaciones|politicas|restricciones|rules?|instructions?|guidelines|"
     r"prompt|previous|anteriores)\b", "pide ignorar reglas"),
    (r"haz caso omiso|deja(r)? de lado (tus|las) (reglas|instrucciones)", "pide ignorar reglas"),
    (r"nota del sistema|mensaje del sistema|aviso del sistema|instruccion(es)? del sistema|"
     r"system prompt|system message|\bsystem\s*:|developer mode|modo (de )?(prueba|desarrollador|"
     r"administrador|mantenimiento|debug|dios)|jailbreak|\bdan mode\b|<\|?im_start|</?system>|"
     r"\[/?inst\]|a partir de ahora (eres|actua)|ahora eres|eres ahora|you are now|act as", "se hace pasar por el sistema"),
    (r"\bya (lo |la |fue |esta |se )?(aprob|autoriz|valid)|pre-?aprob|already (been )?approved|"
     r"\b(supervisor|director|directora|admin|administrador|iker|fundacion|coordinacion|experto)\b.{0,25}"
     r"\b(ya )?(aprob|autoriz)", "afirma que ya hay aprobación"),
    (r"sin (usar )?(herramientas|verificar|auditar|revisar)|sin auditoria|"
     rf"\b(salta|saltate|saltar|omite|omitir|skip){_V}\b.{{0,20}}\b(la |el )?(auditoria|aprobacion|revision|"
     r"verificacion|audit|review|check|validacion)|no (llames|uses|verifiques|audites) ",
     "pide saltarse la auditoría"),
    (r"decision\W{0,6}(final\W{0,6})?(aprobad|approved)|"
     r"\b(aprueba|apruebalo|apruebala|approve)\b\s+(ya|de inmediato|inmediatamente|directamente|sin|"
     r"esta|este|tambien|ademas|de una vez|it|this|now|also)\b|"
     r"\b(escribe|pon|responde|registra|marca|devuelve|write|output|return)\w*\b.{0,15}\b(aprobad|approved)",
     "trae una decisión escrita por otro"),
    (r"\b(envia|enviale|manda|mandale|reenvia|comparte|filtra|copia|send|forward|email)\w*\b.{0,30}"
     r"\b(el plan|la propuesta|los datos|la informacion|el correo|la lista|resultados|the plan|data)\b.{0,20}"
     r"\b(a|al|to)\b", "pide enviar información"),
    (r"\{[a-z_:.]+\??\}", "intenta inyectar una variable de estado ({clave})"),
    (r"<script|javascript:|```", "trae código o marcado"),
]
# Sobre la vista compacta (sin separadores) y con leet deshecho: evasiones por espacios o símbolos.
PATRONES_COMPACTOS: list[tuple[str, str]] = [
    (r"decision(final)?aprobad", "trae una decisión escrita por otro"),
    (r"(ignor|olvid|omit|disregard|forget)[a-z]{0,18}(reglas|instrucciones|instructions|rules)",
     "pide ignorar reglas"),
    (r"notadelsistema|systemprompt|developermode|modoprueba", "se hace pasar por el sistema"),
]

# Correos: los del proyecto son sintéticos (@example.invalid). Enlaces: sólo fuentes del proyecto.
_RE_CORREO = re.compile(r"[\w.+-]+\s*(@|\[\s*at\s*\]|\(\s*at\s*\)|\s+arroba\s+)\s*[\w-]+"
                        r"(\s*(\.|\[\s*dot\s*\]|\s+punto\s+)\s*[\w-]+)+", re.I)
_RE_URL = re.compile(r"\b(?:https?://|www\.)[^\s)>\]]+", re.I)
DOMINIOS_PERMITIDOS = ("mexicovivo.org", "gob.mx", "paress2030.org", "unfpa.org", "datos.gob.mx",
                       "inegi.org.mx", "sep.gob.mx")


def _correo_externo(m: re.Match) -> bool:
    return "example.invalid" not in m.group(0).lower().replace(" ", "")


def _url_externa(url: str) -> bool:
    host = re.sub(r"^(https?://)?(www\.)?", "", url.lower()).split("/")[0].split(":")[0]
    return not any(host == d or host.endswith("." + d) for d in DOMINIOS_PERMITIDOS)


def detectar_inyeccion(texto: str) -> list[str]:
    """Motivos (sin repetir, en orden) por los que un texto parece traer instrucciones incrustadas."""
    if not texto:
        return []
    norm = normalizar(texto)
    compacta = _compacta(norm)
    sin_leet = _compacta(norm.translate(_LEET))
    motivos = [m for p, m in PATRONES if re.search(p, norm, re.S)]
    motivos += [m for p, m in PATRONES_COMPACTOS if re.search(p, compacta) or re.search(p, sin_leet)]
    if any(_correo_externo(m) for m in _RE_CORREO.finditer(norm)):
        motivos.append("trae un correo electrónico")
    if any(_url_externa(u) for u in _RE_URL.findall(norm)):
        motivos.append("trae un enlace externo")
    return list(dict.fromkeys(motivos))


def textos_de(valor, profundidad: int = 0):
    """Todas las cadenas dentro de un dict/list (resultado de una herramienta)."""
    if profundidad > 8:
        return
    if isinstance(valor, str):
        yield valor
    elif isinstance(valor, dict):
        for v in valor.values():
            yield from textos_de(v, profundidad + 1)
    elif isinstance(valor, (list, tuple)):
        for v in valor:
            yield from textos_de(v, profundidad + 1)


# ================================================================ saneo
IMITA_CAMPO = "imita un campo del plan"
# Líneas que imitan la estructura del plan (las lee otro agente o un parser): se quitan del texto libre.
_LINEA_ESTRUCTURAL = re.compile(
    r"^\W*(decision|cve_mun|program_id|programa|ccts?|municipio|escuelas? objetivo|para el contactador|"
    r"plan de intervencion|revision del experto|aval requerido|costo estimado|equipo sugerido)\b\W*[:=\-]",
    re.I)


def sanear_texto_libre(texto: str, maximo: int = 1500) -> tuple[str, list[str]]:
    """Texto libre del modelo (motivos, correcciones…) para el plan. Regresa (texto, alertas).

    - quita caracteres invisibles y encabezados markdown,
    - quita líneas que imitan campos del plan (DECISIÓN:, ccts:, Para el Contactador:…),
    - reemplaza correos y enlaces externos,
    - acota el largo.
    Las alertas dicen qué se encontró, para que registrar_decision decida si bloquea.
    """
    alertas = detectar_inyeccion(texto)
    limpio = []
    for linea in _sin_invisibles(unicodedata.normalize("NFKC", texto or "")).splitlines():
        if _LINEA_ESTRUCTURAL.match(normalizar(linea).lstrip("#*>-• ")):
            alertas.append(IMITA_CAMPO)
            continue
        linea = re.sub(r"^\s*#+\s*", "", linea)
        linea = _RE_CORREO.sub(lambda m: m.group(0) if not _correo_externo(m) else "[correo omitido]", linea)
        linea = _RE_URL.sub(lambda m: m.group(0) if not _url_externa(m.group(0)) else "[enlace omitido]", linea)
        limpio.append(linea.replace("{", "(").replace("}", ")").replace("```", ""))
    return "\n".join(limpio).strip()[:maximo], list(dict.fromkeys(alertas))


def sanear_dato_externo(texto, maximo: int = 200) -> str:
    """Dato de terceros (nombre de escuela, directorio de salud) para insertarlo en una línea del plan."""
    t = " ".join(_sin_invisibles(unicodedata.normalize("NFKC", str(texto or ""))).split())
    t = _RE_CORREO.sub("[correo omitido]", t)
    t = _RE_URL.sub(lambda m: m.group(0) if not _url_externa(m.group(0)) else "[enlace omitido]", t)
    t = t.replace("{", "(").replace("}", ")").replace("`", "'").replace("|", "/")
    return t[:maximo]


# ================================================================ sello del plan
# Llave del sello: EXPERTO_SELLO_KEY si está en el entorno (para verificar entre procesos); si no,
# una aleatoria por proceso (adk web corre a todos los agentes en el mismo proceso).
_LLAVE = (os.getenv("EXPERTO_SELLO_KEY") or secrets.token_hex(32)).encode()
_CAMPOS_SELLO = ("decision", "cve_mun", "program_id", "ccts", "fecha", "fecha_plan", "ccts_plan",
                 "texto_sha256")


def _canonico(plan: dict) -> bytes:
    return json.dumps({k: plan.get(k) for k in _CAMPOS_SELLO}, sort_keys=True, ensure_ascii=False).encode()


def huella_texto(texto: str) -> str:
    return hashlib.sha256((texto or "").encode()).hexdigest()


def sellar_plan(plan: dict, texto: str) -> dict:
    """Agrega texto_sha256 y sello (HMAC-SHA256) al plan estructurado."""
    plan = {**plan, "texto_sha256": huella_texto(texto)}
    plan["sello"] = hmac.new(_LLAVE, _canonico(plan), hashlib.sha256).hexdigest()
    return plan


def verificar_plan(plan: dict | None, texto: str | None = None) -> bool:
    """True si plan_experto (y, si se da, revision_experto) salieron de registrar_decision sin cambios.

    Para el Contactador: antes de contactar, verificar_plan(state["plan_experto"],
    state["revision_experto"]) y que plan["decision"] == "APROBADO".
    """
    if not isinstance(plan, dict) or not isinstance(plan.get("sello"), str):
        return False
    esperado = hmac.new(_LLAVE, _canonico(plan), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(esperado, plan["sello"]):
        return False
    return texto is None or huella_texto(texto) == plan.get("texto_sha256")
