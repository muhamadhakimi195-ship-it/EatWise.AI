from rag.rag_service import EatWiseRAG


rag = EatWiseRAG()

predicted_food = "nasi lemak"

query = f"""
The user uploaded a food image. The predicted food is {predicted_food}.
Give hypertension-friendly advice about sodium, DASH diet, portion control,
and healthier Malaysian food modification.
"""

chunks = rag.retrieve(query, top_k=5)

print(f"Predicted food: {predicted_food}")
print("=" * 80)

for i, chunk in enumerate(chunks, start=1):
    print(f"\nRetrieved Chunk {i}")
    print(f"Title: {chunk['metadata'].get('title')}")
    print(f"Method: {chunk['metadata'].get('method_name')}")
    print(f"Source: {chunk['metadata'].get('source')}")
    print("-" * 60)
    print(chunk["text"][:600])