"""Servidor MCP del Contactador (stdio): datos de escuelas de la SEP, solo lectura.

Igual que en el hackathon: no se reescriben las herramientas, se importan de agent.py y se registran.
Prueba:  .venv/bin/python AgentContactador/mcp_contactador/probar_tools.py
Ojo: un servidor stdio habla por stdout; un print() rompe la conexión (usen sys.stderr).
"""
import sys
from pathlib import Path

# Raíz del proyecto en el path para importar AgentContactador y data_sources
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from AgentContactador.agent import buscar_escuelas, ficha_escuela  # noqa: E402

try:  # SDK de MCP 2.x
    from mcp.server import MCPServer as _Server
except ImportError:  # SDK de MCP 1.x
    from mcp.server.fastmcp import FastMCP as _Server

servidor = _Server(
    "contactador-escuelas",
    instructions=(
        "Escuelas con las que trabaja Fundación México Vivo (formato 911 y catálogo de centros de "
        "trabajo de la SEP). Solo lectura. Los correos son sintéticos (@example.invalid). "
        "No inventes campos que no regrese la herramienta."
    ),
)
servidor.tool()(buscar_escuelas)
servidor.tool()(ficha_escuela)

if __name__ == "__main__":
    servidor.run(transport="stdio")
