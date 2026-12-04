"""Se conecta al servidor MCP como lo haría cualquier cliente, muestra sus tools y prueba una."""
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVIDOR = Path(__file__).resolve().parent / "server.py"


async def main():
    params = StdioServerParameters(command=sys.executable, args=[str(SERVIDOR)])
    async with stdio_client(params) as (leer, escribir):
        async with ClientSession(leer, escribir) as sesion:
            await sesion.initialize()
            tools = await sesion.list_tools()
            print("Tools:", [t.name for t in tools.tools])
            r = await sesion.call_tool("buscar_en_documentos",
                                       {"pregunta": "con quién coordinarse para llegar a las escuelas", "k": 2})
            print(r.content[0].text)


asyncio.run(main())
