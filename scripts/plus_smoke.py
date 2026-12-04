"""Essai réel des outils plane-plus contre une instance plane-plus (serveur stdio en mémoire).

    PLANE_API_KEY=... PLANE_BASE_URL=http://localhost:8000 PLANE_WORKSPACE_SLUG=demo \
        uv run python scripts/plus_smoke.py plus_cycle '{"action": "list_active"}'
"""

import asyncio
import json
import sys

from fastmcp import Client

from plane_mcp.server import get_stdio_mcp


async def main(tool: str, args: dict) -> None:
    async with Client(get_stdio_mcp()) as client:
        tools = {t.name for t in await client.list_tools()}
        print(f"{len(tools)} outils ; {tool} présent : {tool in tools}")
        result = await client.call_tool(tool, args, raise_on_error=False)
        for block in result.content:
            print(getattr(block, "text", block))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], json.loads(sys.argv[2] if len(sys.argv) > 2 else "{}")))
