"""Servidor MCP del Contactador (stdio): búsqueda en las guías ENAPEA y PARESS (RAG), solo lectura.

Igual que en el hackathon: no se reescriben las herramientas, se importan de agent.py y se registran.
Prueba:  .venv/bin/python AgentContactador/mcp_contactador/probar_tools.py
Ojo: un servidor stdio habla por stdout; un print() rompe la conexión (usen sys.stderr).
"""
import sys
from pathlib import Path

# Raíz del proyecto en el path para importar AgentContactador y data_sources
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from AgentContactador.agent import buscar_en_documentos  # noqa: E402

try:  # SDK de MCP 2.x
    from mcp.server import MCPServer as _Server
except ImportError:  # SDK de MCP 1.x
    from mcp.server.fastmcp import FastMCP as _Server

servidor = _Server(
    "contactador-documentos",
    instructions=(
        "Guías de la ENAPEA y de PARESS (PDF indexados en ChromaDB). Solo lectura. "
        "Regresa fragmentos con documento y página; no inventes lo que no digan."
    ),
)
servidor.tool()(buscar_en_documentos)

if __name__ == "__main__":
    servidor.run(transport="stdio")
