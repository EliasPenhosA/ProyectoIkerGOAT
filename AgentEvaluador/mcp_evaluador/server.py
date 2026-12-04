"""Servidor MCP del Evaluador (stdio): datos públicos de CONAPO, SEP y Salud, sólo lectura.

No se reescriben las herramientas: se importan de herramientas.py y se registran.
Prueba:  .venv/bin/python AgentEvaluador/mcp_evaluador/probar_tools.py
Ojo: un servidor stdio habla por stdout; un print() rompe la conexión (usen sys.stderr).
"""
import importlib.util
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))   # para importar data_sources

# Se carga herramientas.py directo (sin pasar por AgentEvaluador/__init__.py, que construye el
# agente y su conexión MCP): el servidor sólo necesita las funciones.
_spec = importlib.util.spec_from_file_location(
    "evaluador_herramientas", Path(__file__).resolve().parents[1] / "herramientas.py")
h = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(h)

try:  # SDK de MCP 2.x
    from mcp.server import MCPServer as _Server
except ImportError:  # SDK de MCP 1.x
    from mcp.server.fastmcp import FastMCP as _Server

servidor = _Server(
    "evaluador-datos-publicos",
    instructions=(
        "Datos públicos de México para priorizar intervenciones de salud sexual y reproductiva "
        "adolescente: tasa específica de fecundidad adolescente por municipio (CONAPO 2023), índice "
        "de marginación municipal (CONAPO 2015), escuelas del formato 911 de la SEP y Servicios "
        "Amigables de la Secretaría de Salud (cobertura de gobierno). Los municipios se identifican "
        "con la clave INEGI de 5 dígitos (cve_mun) y las escuelas con su CCT. evaluar_solicitud "
        "responde si atender la solicitud de una escuela. Sólo lectura. Cita la fuente al usar una cifra."
    ),
)

for herramienta in (h.municipios_sin_cobertura, h.municipios_prioritarios, h.perfil_municipio,
                    h.escuelas_municipio, h.cobertura_gobierno, h.buscar_centros_amigables,
                    h.comparar_municipios, h.ficha_para_experto, h.evaluar_solicitud,
                    h.priorizar_solicitudes):
    servidor.tool()(herramienta)

if __name__ == "__main__":
    servidor.run(transport="stdio")
