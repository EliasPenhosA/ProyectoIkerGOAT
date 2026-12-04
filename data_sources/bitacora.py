"""Bitácora de contactos: data/bitacora_contactos.jsonl (no se sube a git).

La escribe el Contactador (enviar_correo, con aprobación humana) y la leen el Contactador
(historial_contactos) y el Experto (no repetir un programa en el mismo municipio antes de 12 meses).

Esto lo hicimos para que no se manden mails, pero se refleje lo que se haría en la bitácora.
Se puede cambiar a un envío real para mandar correos.
"""
import json

from .base import DATA_DIR

RUTA = DATA_DIR / "bitacora_contactos.jsonl"


def leer() -> list[dict]:
    """Todos los registros, del más viejo al más nuevo. Una línea dañada se salta."""
    if not RUTA.exists():
        return []
    registros = []
    with open(RUTA, encoding="utf-8") as f:
        for linea in f:
            if not linea.strip():
                continue
            try:
                registros.append(json.loads(linea))
            except json.JSONDecodeError:
                continue
    return registros


def registrar(registro: dict) -> None:
    """Agrega un registro al final de la bitácora."""
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    with open(RUTA, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
