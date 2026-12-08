
from src.retriever import Retriever


class RAGPipeline:

    def __init__(self):

        self.retriever = Retriever()

    def retrieve_context(self, query, top_k=3):

        results = self.retriever.search(
            query,
            top_k=top_k
        )

        context_blocks = []
        sources = []

        for result in results:

            metadata = result["metadata"]

            source_id = f"S{result['rank']}"

            block = (
                f"[{source_id}]\n"
                f"Title: {metadata['title']}\n"
                f"Section: {metadata['section']}\n"
                f"Source: {metadata['source']}\n"
                f"Content:\n{result['content']}"
            )

            context_blocks.append(block)

            sources.append({
                "source_id": source_id,
                "chunk_id": result["chunk_id"],
                "title": metadata["title"],
                "section": metadata["section"],
                "source": metadata["source"],
                "similarity_score": result["similarity_score"]
            })

        return {
            "query": query,
            "context": "\n\n".join(context_blocks),
            "sources": sources
        }


if __name__ == "__main__":

    rag = RAGPipeline()

    query = (
        "How should I investigate sustained high "
        "CPU utilization and increased request latency?"
    )

    result = rag.retrieve_context(
        query,
        top_k=3
    )

    print("\n--- SENTINEL AI RAG CONTEXT ---")

    print("\nQuery:", result["query"])

    print("\nRetrieved context:\n")
    print(result["context"])

    print("\n--- SOURCE REFERENCES ---")

    for source in result["sources"]:

        print(
            f"[{source['source_id']}] "
            f"{source['chunk_id']} | "
            f"Score: {source['similarity_score']:.4f}"
        )

    print("\nContext construction completed successfully!")
