import json
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer


BASE_DIR = Path(__file__).resolve().parent
CHUNKS_PATH = BASE_DIR / "chunks.jsonl"
DB_PATH = BASE_DIR / "chroma_db"

COLLECTION_NAME = "eatwise_knowledge"


def load_chunks():
    chunks = []

    with open(CHUNKS_PATH, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                chunks.append(json.loads(line))

    return chunks


def build_embedding_text(chunk):
    metadata = chunk.get("metadata", {})
    title = metadata.get("title", "")
    keywords = ", ".join(metadata.get("retrieval_keywords", []))
    text = chunk.get("text", "")

    return f"{title}\n{text}\nKeywords: {keywords}"


def main():
    print("Loading embedding model...")
    model = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

    print("Loading chunks...")
    chunks = load_chunks()

    client = chromadb.PersistentClient(path=str(DB_PATH))

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"description": "EatWise.AI hypertension and nutrition RAG knowledge base"}
    )

    ids = []
    documents = []
    embeddings = []
    metadatas = []

    for chunk in chunks:
        chunk_id = chunk["id"]
        metadata = chunk["metadata"]

        embedding_text = build_embedding_text(chunk)
        embedding = model.encode(embedding_text).tolist()

        source_files = metadata.get("source_files", [])
        source_text = "; ".join(
            f"{src.get('filename', '')} pages {src.get('pages', '')}"
            for src in source_files
        )

        ids.append(chunk_id)
        documents.append(chunk["text"])
        embeddings.append(embedding)
        metadatas.append({
            "chunk_id": metadata.get("chunk_id", chunk_id),
            "method_id": metadata.get("method_id", ""),
            "method_name": metadata.get("method_name", ""),
            "title": metadata.get("title", ""),
            "source": source_text,
            "safety_tier": metadata.get("safety_tier", ""),
            "keywords": ", ".join(metadata.get("retrieval_keywords", []))
        })

    print(f"Ingesting {len(ids)} chunks into ChromaDB...")

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    print("RAG knowledge base created successfully.")
    print(f"Saved at: {DB_PATH}")


if __name__ == "__main__":
    main()