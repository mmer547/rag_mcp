import asyncio

from rag_mcp.rag_engine import RagEngine


async def main():
    engine = RagEngine()
    engine.initialize()

    result = engine.index_docs()
    print(f"Index result: {result['message']}")
    print(f"Files indexed: {result.get('files_indexed', 'N/A')}")
    print(f"Chunks indexed: {result.get('chunks_indexed', 'N/A')}")

    sources = engine.list_sources()
    print(f"\nSources ({len(sources)}):")
    for s in sources:
        print(f"  - {s}")

    queries = [
        "MCP サーバーのセットアップ方法",
        "埋め込みモデル",
        "ChromaDB",
    ]

    for q in queries:
        print(f"\n=== Query: {q} ===")
        results = engine.search(q, top_k=2)
        if results:
            for r in results:
                print(f"  [{r['source']}] (score: {r['score']:.4f})")
                print(f"  {r['content'][:120]}...")
                print()
        else:
            print("  No results found.")

    print("\nAll tests passed!")


if __name__ == "__main__":
    asyncio.run(main())
