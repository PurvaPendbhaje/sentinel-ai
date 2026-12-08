
import numpy as np

from src.embedding_model import load_embedding_model
from src.vector_store import load_vector_store


class Retriever:

    def __init__(self):

        self.chunks, self.embeddings = load_vector_store()
        self.model = load_embedding_model()

    def search(self, query, top_k=3):

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty")

        if not isinstance(top_k, int) or top_k < 1:
            raise ValueError("top_k must be a positive integer")

        tokens = self.model.tokenizer(
            query,
            add_special_tokens=True,
            truncation=False
        )["input_ids"]

        if len(tokens) > self.model.max_seq_length:
            raise ValueError("Query exceeds model token limit")

        query_embedding = self.model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False
        )[0]

        if not np.isfinite(query_embedding).all():
            raise ValueError("Invalid query embedding")

        # Cosine similarity for normalized vectors
        scores = self.embeddings @ query_embedding

        top_indices = np.argsort(
            -scores, kind="stable"
        )[:top_k]

        results = []

        for rank, index in enumerate(top_indices, start=1):

            chunk = self.chunks[index]

            results.append({
                "rank": rank,
                "chunk_id": chunk["chunk_id"],
                "similarity_score": float(scores[index]),
                "content": chunk["content"],
                "metadata": chunk["metadata"]
            })

        return results


if __name__ == "__main__":

    retriever = Retriever()

    queries = [
        "Why is my processor overloaded?",
        "My application keeps consuming more RAM",
        "Requests are waiting for storage operations",
        "Communication between services is slow",
        "Some transmitted packets never arrive"
    ]

    for query in queries:

        print("\n" + "=" * 60)
        print("Query:", query)

        results = retriever.search(query, top_k=3)

        for result in results:

            print(
                f"Rank: {result['rank']} | "
                f"Score: {result['similarity_score']:.4f} | "
                f"Chunk: {result['chunk_id']}"
            )

            print("Source:", result["metadata"]["source"])
            print("Section:", result["metadata"]["section"])

    print("\nSemantic retrieval completed successfully!")
