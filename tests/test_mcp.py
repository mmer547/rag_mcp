import asyncio
from pathlib import Path

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

PROJECT_ROOT = Path(__file__).resolve().parent.parent


async def main():
    params = StdioServerParameters(
        command="uv",
        args=["run", "python", "-m", "rag_mcp.server"],
        cwd=str(PROJECT_ROOT),
        env={"HF_HUB_DISABLE_SYMLINKS_WARNING": "1"},
    )

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print(f"Tools ({len(tools.tools)}):")
            for t in tools.tools:
                print(f"  - {t.name}: {t.description}")

            result = await session.call_tool("list_sources", {})
            print(f"\nSources:")
            print(result.content[0].text)

            result = await session.call_tool("search_docs", {"query": "ChromaDB", "top_k": 2})
            print(f"\nSearch results:")
            print(result.content[0].text)

            print("\nMCP server test: PASSED")


if __name__ == "__main__":
    asyncio.run(main())
