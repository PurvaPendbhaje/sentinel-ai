
import numpy as np

from sentence_transformers import SentenceTransformer

from src.document_loader import load_documents
from src.text_chunker import chunk_documents


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def load_embedding_model():

    print("Loading embedding model:", MODEL_NAME)

    model = SentenceTransformer(
        MODEL_NAME,
        device="cpu"
    )

    return model


def generate_embeddings(chunks, model):

    texts = [
        chunk["content"]
        for chunk in chunks
    ]

    # Check token lengths before embedding
    token_lengths = [
        len(
            model.tokenizer(
                text,
                add_special_tokens=True,
                truncation=False
            )["input_ids"]
        )
        for text in texts
    ]

    print("\n--- TOKEN LENGTH ANALYSIS ---")

    print("Minimum tokens:", min(token_lengths))
    print("Maximum tokens:", max(token_lengths))
    print("Average tokens:", round(np.mean(token_lengths), 2))
    print("Model token limit:", model.max_seq_length)

    if max(token_lengths) > model.max_seq_length:
        raise ValueError(
            "Some chunks exceed the model token limit"
        )

    # Generate normalized embeddings
    embeddings = model.encode(
        texts,
        batch_size=16,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    # Validate generated embeddings
    expected_shape = (len(chunks), 384)

    if embeddings.shape != expected_shape:
        raise ValueError("Unexpected embedding shape")

    if not np.isfinite(embeddings).all():
        raise ValueError("Invalid embedding values")

    norms = np.linalg.norm(embeddings, axis=1)

    if not np.allclose(norms, 1.0, atol=1e-5):
        raise ValueError("Embeddings are not normalized")

    return embeddings


if __name__ == "__main__":

    documents = load_documents()

    chunks = chunk_documents(documents)

    model = load_embedding_model()

    embeddings = generate_embeddings(chunks, model)

    print("\n--- SENTINEL AI EMBEDDINGS ---")

    print("Total documents:", len(documents))
    print("Total chunks:", len(chunks))
    print("Embedding shape:", embeddings.shape)
    print("Embedding dimensions:", embeddings.shape[1])
    print("Data type:", embeddings.dtype)
    print("Total values:", embeddings.size)
    print("Memory usage (bytes):", embeddings.nbytes)

    print("\nFirst chunk:", chunks[0]["chunk_id"])

    print("First 10 embedding values:")
    print(embeddings[0][:10])

    print("\nFirst embedding L2 norm:")
    print(np.linalg.norm(embeddings[0]))

    print("\nEmbedding generation completed successfully!")
