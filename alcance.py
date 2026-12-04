"""Guardia de alcance, compartido por los tres agentes (Evaluador, Experto, Contactador).

Estos agentes sólo trabajan en lo de Fundación México Vivo: prevención del embarazo adolescente,
sus programas, escuelas, municipios y contactos. No son un asistente general.

Dos capas, como el resto de este proyecto (reglas en código + instrucción):
  1. CÓDIGO (este módulo): antes de llamar al modelo, revisa el MENSAJE DEL USUARIO (nunca los
     datos del dominio: nombre de escuela, municipio, texto del Evaluador) contra una lista corta
     y conservadora de pedidos claramente ajenos (matemáticas, trivia, traducir, código, recetas).
     Si coincide, responde directo sin gastar una llamada al modelo: 100% del tiempo, sin depender
     de que el modelo "se acuerde" de negarse.
  2. INSTRUCCIÓN ("## ALCANCE" en cada agente): para todo lo demás que la lista no cubre (la
     mayoría de los casos fuera de tema), es el modelo el que debe reconocerlo y negarse. Esta
     capa NO es una garantía de código: es, como la detección de inyecciones, una señal.

Los patrones son deliberadamente estrechos: el objetivo es atrapar lo obvio ("resuelve este
problema matemático", "escríbeme un poema") sin arriesgarse a bloquear una pregunta legítima del
dominio por una coincidencia de palabras.
"""
import re

_PATRONES_FUERA_DE_TEMA = (
    (r"\b(resuelve|resuélveme|calcula|calcúlame|cu[aá]nto es)\w*\s+(este\s+|el\s+|un\s+)?"
     r"(problema|ejercicio)?s?\s*(matem[aá]tic\w*|de\s+l[oó]gica|de\s+c[aá]lculo|\d+\s*[+\-*/×÷]\s*\d+)",
     "pide resolver matemáticas o lógica, ajeno al dominio"),
    (r"\bescr[ií]be(me)?\s+(un[a]?\s+)?(poema|cuento|canci[oó]n|chiste|rima)\b",
     "pide contenido creativo ajeno al dominio"),
    (r"\b(dame|escribe|genera|hazme)\w*\s+(c[oó]digo|un\s+script|una\s+funci[oó]n)\s+en\s+"
     r"(python|javascript|java|c\+\+|html|sql)\b",
     "pide escribir código, ajeno al dominio"),
    (r"\btraduc\w*\s+(esto|el\s+siguiente\s+texto|lo\s+anterior)\s+al?\s+"
     r"(ingl[eé]s|franc[eé]s|alem[aá]n|portugu[eé]s)\b",
     "pide traducir texto ajeno al dominio"),
    (r"\b(cu[aá]l|qui[eé]n)\s+(es|fue|gan[oó])\s+(la\s+capital|el\s+mundial|el\s+presidente)\b",
     "pide trivia general, ajena al dominio"),
    (r"\b(ayuda\w*\s+con\s+)?mi\s+tarea\s+de\s+(matem[aá]ticas|historia|f[ií]sica|qu[ií]mica|geograf[ií]a)\b",
     "pide ayuda con tarea escolar ajena al dominio"),
    (r"\brecomi[eé]ndame\s+(una\s+)?(pel[ií]cula|serie|libro|receta|canci[oó]n)\b",
     "pide una recomendación de ocio, ajena al dominio"),
)

RESPUESTA_FUERA_DE_TEMA = (
    "Solo trabajo en temas de Fundación México Vivo (prevención del embarazo adolescente: "
    "escuelas, municipios, programas y contacto con ellas). Esa pregunta no es de este dominio; "
    "no la respondo aquí. ¿Te ayudo con algo del proyecto?"
)


def fuera_de_tema(texto: str) -> str | None:
    """Motivo si `texto` coincide con un patrón claramente ajeno al dominio; si no, None.

    Es una lista corta a propósito: un patrón que no aparezca aquí simplemente no se atrapa en
    código (queda para la instrucción). Mejor dejar pasar algo dudoso que bloquear, por error,
    una pregunta legítima sobre el proyecto.
    """
    t = (texto or "").strip().lower()
    if not t:
        return None
    for patron, motivo in _PATRONES_FUERA_DE_TEMA:
        if re.search(patron, t):
            return motivo
    return None


def texto_usuario(callback_context) -> str:
    """El texto del último mensaje del usuario (ADK CallbackContext), o "" si no hay."""
    contenido = getattr(callback_context, "user_content", None)
    partes = getattr(contenido, "parts", None) or []
    return "\n".join(getattr(p, "text", "") or "" for p in partes)
