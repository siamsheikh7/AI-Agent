
import json
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

CHUNKS_FILE = Path("knowledge_base/chunks/ckd_chunks.jsonl")
DB_PATH = Path("knowledge_base/chroma_db")

COLLECTION_NAME = "ckd_medical_knowledge"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

def main():
    if not CHUNKS_FILE.exists():
        raise FileNotFoundError(f"Chunks file not found: {CHUNKS_FILE}")

    print("Loading document chunks...")

    chunks = []

    with CHUNKS_FILE.open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                chunks.append(json.loads(line))

    if not chunks:
        raise ValueError("No document chunks found.")

    print(f"Total chunks: {len(chunks)}")

    print("\nLoading embedding model...")
    print(f"Model: {EMBEDDING_MODEL}")
    print("First run may download the model. Please wait.")

    model = SentenceTransformer(
        EMBEDDING_MODEL,
        device="cpu"
    )

    print("\nConnecting to ChromaDB...")

    DB_PATH.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(DB_PATH))

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"}
    )

    batch_size = 32

    print("\nGenerating embeddings and storing chunks...")

    for start in range(0, len(chunks), batch_size):
        batch = chunks[start:start + batch_size]

        texts = [item["text"] for item in batch]
        ids = [item["id"] for item in batch]
        metadatas = [item["metadata"] for item in batch]

        embeddings = model.encode(
            texts,
            batch_size=16,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False
        )

        collection.upsert(
            ids=ids,
            documents=texts,
            metadatas=metadatas,
            embeddings=embeddings.tolist()
        )

        print(
            f"Processed {min(start + batch_size, len(chunks))}"
            f" / {len(chunks)} chunks"
        )

    print("\n===== VECTOR DATABASE COMPLETE =====")
    print(f"Collection: {COLLECTION_NAME}")
    print(f"Stored documents: {collection.count()}")
    print(f"Database location: {DB_PATH.resolve()}")

    print("\nTesting similarity search...")

    test_question = "What are the symptoms and signs of chronic kidney disease?"

    query_embedding = model.encode(
        [test_question],
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    results = collection.query(
        query_embeddings=query_embedding.tolist(),
        n_results=3,
        include=["documents", "metadatas", "distances"]
    )

    for index, document in enumerate(results["documents"][0]):
        print(f"\nResult {index + 1}")
        print(f"Source: {results['metadatas'][0][index]['source']}")
        print(f"Distance: {results['distances'][0][index]:.4f}")
        print(document[:400])

if __name__ == "__main__":
    main()
