"""Does the official MCP client accept the server we wrote by hand?"""
import asyncio, sys
from mcp import Client, StdioServerParameters
async def main():
    async with Client(StdioServerParameters(command=sys.executable, args=["server.py"])) as client:
        tools = await client.list_tools(); print("official client sees:", [t.name for t in tools.tools])
        for name, args in (("get_product", {"product_id": 9291}), ("units_sold", {"product_id": 9291}), ("top_sellers", {"limit": 3}), ("get_product", {"product_id": 99999}), ("delete_everything", {})):
            r = await client.call_tool(name, args); print(f"  {name}({args}) ->", "ERROR:" if r.is_error else "ok:", r.content[0].text)
asyncio.run(main())
