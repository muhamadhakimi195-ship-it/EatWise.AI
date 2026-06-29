# EatWise.AI Professional RAG Knowledge Corpus v2

This package is structured for a production-style RAG pipeline. It is not just raw notes; it contains atomic retrieval chunks, stable chunk IDs, metadata, source references, safety boundaries, and QA seed pairs.

## Recommended ingestion

Use `chunks.jsonl` as the main ingestion file. Each line has:

```json
{
  "id": "METHOD_NAME_001",
  "text": "atomic passage for retrieval",
  "metadata": {
    "method_id": "...",
    "title": "...",
    "source_files": [{"filename": "...", "pages": "..."}],
    "retrieval_keywords": ["..."],
    "safety_tier": "health_lifestyle_educational"
  }
}
```

For debugging or manual editing, use the files inside `methods/`. Each file is divided by method and uses `=== CHUNK START ===` and `=== CHUNK END ===` markers.

## Retrieval design

Recommended embedding text:

```text
<title> + "
" + <text> + "
Keywords: " + comma_join(retrieval_keywords)
```

Recommended metadata filters:
- `method_id` for routing: DASH, sodium, Malaysian food, label reading, assessment, COMBI, safety.
- `source_files.filename` for citation display.
- `safety_tier` to prevent mixing with non-health content.
- `language` for future BM/English multilingual expansion.

Recommended retrieval settings:
- top_k: 4-6
- reranking: yes, especially for food recognition outputs
- answer citations: include source filename and page metadata from retrieved chunks
- fallback: if retrieval is weak, ask for missing details instead of guessing

## Important safety boundary

This corpus supports nutrition education and lifestyle guidance. It must not be used to diagnose hypertension, modify medication, or replace advice from doctors, pharmacists, or dietitians.
