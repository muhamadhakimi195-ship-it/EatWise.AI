import json
from pathlib import Path

# Example: load EatWise.AI RAG chunks for embedding/vector DB ingestion.
# Replace `embed()` and `vector_db.upsert()` with your actual implementation.

corpus_path = Path("chunks.jsonl")

records = []
with corpus_path.open("r", encoding="utf-8") as f:
    for line in f:
        rec = json.loads(line)
        # Good embedding text: title + main text + keywords.
        md = rec["metadata"]
        rec["embedding_text"] = (
            md["title"] + "\n" + rec["text"] + "\nKeywords: " + ", ".join(md["retrieval_keywords"])
        )
        records.append(rec)

print(f"Loaded {len(records)} chunks")
print(records[0]["id"])
print(records[0]["embedding_text"][:500])
