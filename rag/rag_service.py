import chromadb
from pathlib import Path
from sentence_transformers import SentenceTransformer


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "chroma_db"

COLLECTION_NAME = "eatwise_knowledge"


class EatWiseRAG:
    def __init__(self):
        self.model = SentenceTransformer(
            "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        )

        self.client = chromadb.PersistentClient(path=str(DB_PATH))
        self.collection = self.client.get_or_create_collection(COLLECTION_NAME)

    def retrieve(self, query: str, top_k: int = 5):
        query_embedding = self.model.encode(query).tolist()

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k
        )

        retrieved_chunks = []

        for i in range(len(results["ids"][0])):
            retrieved_chunks.append({
                "id": results["ids"][0][i],
                "text": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "distance": results["distances"][0][i]
            })

        return retrieved_chunks

    def build_context(self, chunks):
        context_blocks = []

        for index, chunk in enumerate(chunks, start=1):
            metadata = chunk["metadata"]

            context_blocks.append(
                f"[Source {index}]\n"
                f"Title: {metadata.get('title', '')}\n"
                f"Method: {metadata.get('method_name', '')}\n"
                f"Source: {metadata.get('source', '')}\n"
                f"Content: {chunk['text']}"
            )

        return "\n\n".join(context_blocks)