import csv
import json
from pathlib import Path
from typing import Any, Dict, List

import yaml
from pypdf import PdfReader

from rag_mcp.config import (
    CHROMA_DIR,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    COLLECTION_NAME,
    DOCS_DIR,
    EMBEDDING_MODEL,
    TOP_K,
)


def _load_document(filepath: Path) -> str:
    ext = filepath.suffix.lower()
    if ext in (".txt", ".md"):
        return filepath.read_text(encoding="utf-8")
    elif ext == ".csv":
        with filepath.open(encoding="utf-8") as f:
            reader = csv.reader(f)
            return "\n".join(" | ".join(row) for row in reader)
    elif ext == ".json":
        data = json.loads(filepath.read_text(encoding="utf-8"))
        return json.dumps(data, ensure_ascii=False, indent=2)
    elif ext in (".yaml", ".yml"):
        data = yaml.safe_load(filepath.read_text(encoding="utf-8"))
        return yaml.dump(data, allow_unicode=True, default_flow_style=False)
    elif ext == ".pdf":
        reader = PdfReader(str(filepath))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def _chunk_text(text: str, source: str) -> List[Dict[str, Any]]:
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        if end < len(text):
            last_newline = text.rfind("\n", start, end)
            if last_newline > start:
                end = last_newline
        chunk_content = text[start:end].strip()
        if chunk_content:
            chunks.append({
                "content": chunk_content,
                "source": source,
                "chunk_index": len(chunks),
            })
        start = end - CHUNK_OVERLAP if end < len(text) else len(text)
    return chunks


def _make_embedding_function(model_name: str = EMBEDDING_MODEL):
    from chromadb import EmbeddingFunction
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(model_name)

    class _EmbeddingFn(EmbeddingFunction):
        def __call__(self, inputs):
            return model.encode(inputs).tolist()

    return _EmbeddingFn()


class RagEngine:
    def __init__(self):
        self._chroma_client = None
        self._collection = None

    def initialize(self):
        import chromadb

        self._chroma_client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        self._collection = self._chroma_client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=_make_embedding_function(),
        )

    def index_docs(self) -> Dict[str, Any]:
        if self._collection is None:
            self.initialize()

        try:
            self._chroma_client.delete_collection(COLLECTION_NAME)
        except Exception:
            pass
        self._collection = self._chroma_client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=_make_embedding_function(),
        )

        docs_dir = Path(DOCS_DIR)
        if not docs_dir.exists():
            docs_dir.mkdir(parents=True, exist_ok=True)
            return {"status": "ok", "message": f"Created Docs directory at {docs_dir}", "files_indexed": 0}

        file_paths = []
        for ext in ("**/*.txt", "**/*.md", "**/*.csv", "**/*.json", "**/*.yaml", "**/*.yml", "**/*.pdf"):
            file_paths.extend(docs_dir.glob(ext))

        if not file_paths:
            return {"status": "ok", "message": "No documents found in Docs folder", "files_indexed": 0}

        all_chunks = []
        for fp in file_paths:
            try:
                text = _load_document(fp)
                rel_path = str(fp.relative_to(docs_dir))
                all_chunks.extend(_chunk_text(text, rel_path))
            except Exception as e:
                print(f"Warning: Failed to load {fp}: {e}")

        if not all_chunks:
            return {"status": "ok", "message": "No content extracted from documents", "files_indexed": len(file_paths)}

        ids = [f"chunk_{i}" for i in range(len(all_chunks))]
        documents = [c["content"] for c in all_chunks]
        metadatas = [{"source": c["source"], "chunk_index": c["chunk_index"]} for c in all_chunks]

        batch_size = 100
        for i in range(0, len(ids), batch_size):
            self._collection.add(
                documents=documents[i : i + batch_size],
                metadatas=metadatas[i : i + batch_size],
                ids=ids[i : i + batch_size],
            )

        return {
            "status": "ok",
            "message": f"Indexed {len(all_chunks)} chunks from {len(file_paths)} files",
            "files_indexed": len(file_paths),
            "chunks_indexed": len(all_chunks),
        }

    def search(self, query: str, top_k: int = TOP_K) -> List[Dict[str, Any]]:
        if self._collection is None:
            self.initialize()

        count = self._collection.count()
        if count == 0:
            return []

        results = self._collection.query(
            query_texts=[query],
            n_results=min(top_k, count),
        )

        output = []
        for i in range(len(results["ids"][0])):
            output.append({
                "content": results["documents"][0][i],
                "source": results["metadatas"][0][i]["source"],
                "score": float(results["distances"][0][i]) if results.get("distances") else 0.0,
            })
        return output

    def list_sources(self) -> List[str]:
        if self._collection is None:
            self.initialize()

        results = self._collection.get(include=["metadatas"])
        sources = set()
        for meta in results["metadatas"]:
            sources.add(meta["source"])
        return sorted(sources)
