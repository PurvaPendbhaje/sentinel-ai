
import json
from pathlib import Path

import numpy as np

from src.document_loader import load_documents
from src.text_chunker import chunk_documents

from src.embedding_model import (
    MODEL_NAME,
    load_embedding_model,
    generate_embeddings
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

VECTOR_STORE_DIR = PROJECT_ROOT / "data" / "vector_store"

STORE_PATH = VECTOR_STORE_DIR / "knowledge_index.npz"


def save_vector_store(chunks, embeddings):

    if embeddings.shape != (len(chunks), 384):
        raise ValueError(
            "Chunks and embeddings do not match"
        )

    VECTOR_STORE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # Save embeddings and metadata together
    np.savez_compressed(
        STORE_PATH,
        embeddings=embeddings,
        chunks_json=json.dumps(
            chunks,
            ensure_ascii=False
        ),
        model_name=MODEL_NAME
    )

    print("\nVector store saved:", STORE_PATH)


def load_vector_store():

    if not STORE_PATH.exists():
        raise FileNotFoundError(
            "Vector store has not been created"
        )

    with np.load(
        STORE_PATH,
        allow_pickle=False
    ) as store:

        embeddings = store["embeddings"]

        chunks = json.loads(
            store["chunks_json"].item()
        )

        model_name = store["model_name"].item()

    if model_name != MODEL_NAME:
        raise ValueError("Embedding model mismatch")

    if embeddings.shape != (len(chunks), 384):
        raise ValueError("Invalid vector store shape")

    if not np.isfinite(embeddings).all():
        raise ValueError("Invalid embedding values")

    norms = np.linalg.norm(embeddings, axis=1)

    if not np.allclose(norms, 1.0, atol=1e-5):
        raise ValueError("Embeddings are not normalized")

    return chunks, embeddings


if __name__ == "__main__":

    documents = load_documents()

    chunks = chunk_documents(documents)

    model = load_embedding_model()

    embeddings = generate_embeddings(chunks, model)

    # Save the knowledge index
    save_vector_store(chunks, embeddings)

    # Reload the saved index
    loaded_chunks, loaded_embeddings = load_vector_store()

    # Verify that no information was lost
    if chunks != loaded_chunks:
        raise ValueError("Chunk metadata mismatch")

    if not np.array_equal(
        embeddings,
        loaded_embeddings
    ):
        raise ValueError("Embedding values changed")

    print("\n--- SENTINEL AI VECTOR STORE ---")

    print("Stored chunks:", len(loaded_chunks))

    print("Stored embedding shape:", loaded_embeddings.shape)

    print("Index file size (bytes):", STORE_PATH.stat().st_size)

    print("Embedding model:", MODEL_NAME)

    print("\nFirst stored chunk:", loaded_chunks[0]["chunk_id"])

    print("First stored source:", loaded_chunks[0]["metadata"]["source"])

    print("\nVector persistence verification: PASSED")

    print("\nVector store created successfully!")
