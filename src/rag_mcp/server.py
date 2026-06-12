import asyncio

import mcp.server.stdio
import mcp.types as types
from mcp.server import Server
from mcp.server import NotificationOptions

from rag_mcp.config import TOP_K
from rag_mcp.rag_engine import RagEngine

engine = RagEngine()
server = Server("rag-mcp", version="0.1.0")


@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="search_docs",
            description="Search documents in the Docs folder for relevant content",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query",
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "Number of results to return",
                        "default": TOP_K,
                    },
                },
                "required": ["query"],
            },
        ),
        types.Tool(
            name="reindex",
            description="Re-index all documents in the Docs folder",
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
        types.Tool(
            name="list_sources",
            description="List all indexed document sources",
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
    ]


@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    if name == "search_docs":
        query = arguments["query"]
        top_k = arguments.get("top_k", TOP_K)
        results = engine.search(query, top_k)
        if not results:
            return [types.TextContent(type="text", text="No relevant documents found.")]
        parts = []
        for r in results:
            parts.append(f"[Source: {r['source']} (score: {r['score']:.4f})]")
            parts.append(r["content"])
            parts.append("---")
        return [types.TextContent(type="text", text="\n".join(parts))]

    if name == "reindex":
        result = engine.index_docs()
        return [types.TextContent(type="text", text=result["message"])]

    if name == "list_sources":
        sources = engine.list_sources()
        if not sources:
            return [types.TextContent(type="text", text="No indexed sources found.")]
        return [types.TextContent(type="text", text="\n".join(f"- {s}" for s in sources))]

    raise ValueError(f"Unknown tool: {name}")


async def main():
    engine.initialize()
    result = engine.index_docs()
    print(f"Startup: {result['message']}", file=sys.stderr)

    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(
                notification_options=NotificationOptions(),
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())
