
from pathlib import Path

import pandas as pd

from src.retriever import Retriever


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = PROJECT_ROOT / "reports"


TEST_QUERIES = [
    # CPU
    ("Processor utilization stays near maximum",
     "cpu_saturation"),

    ("How can I investigate CPU throttling?",
     "cpu_saturation"),

    ("Computationally expensive tasks are slowing requests",
     "cpu_saturation"),

    # Memory
    ("Heap usage grows continuously over time",
     "memory_pressure"),

    ("Containers restart due to out-of-memory errors",
     "memory_pressure"),

    ("Could excessive caching exhaust available RAM?",
     "memory_pressure"),

    # Disk
    ("Storage read and write latency has increased",
     "disk_io_bottleneck"),

    ("Disk request queues are growing rapidly",
     "disk_io_bottleneck"),

    ("Excessive logging is causing high I/O wait",
     "disk_io_bottleneck"),

    # Network delay
    ("Round-trip time between endpoints has increased",
     "network_delay"),

    ("API communication takes longer than normal",
     "network_delay"),

    ("Network latency is slowing dependent services",
     "network_delay"),

    # Packet loss
    ("Network interfaces report dropped packets",
     "network_packet_loss"),

    ("Packets require frequent retransmission",
     "network_packet_loss"),

    ("Some network messages fail to reach their destination",
     "network_packet_loss")
]


def evaluate_retrieval():

    retriever = Retriever()

    records = []

    for index, (query, expected) in enumerate(
        TEST_QUERIES, start=1
    ):

        results = retriever.search(
            query,
            top_k=len(retriever.chunks)
        )

        retrieved = [
            result["metadata"]["document_id"]
            for result in results
        ]

        relevant_ranks = [
            rank
            for rank, document in enumerate(
                retrieved, start=1
            )
            if document == expected
        ]

        actual_rank = (
            relevant_ranks[0]
            if relevant_ranks else 0
        )

        hit1 = int(actual_rank == 1)
        hit3 = int(0 < actual_rank <= 3)

        reciprocal_rank = (
            1 / actual_rank if actual_rank else 0
        )

        precision3 = sum(
            document == expected
            for document in retrieved[:3]
        ) / 3

        records.append({
            "query": query,
            "expected_document": expected,
            "predicted_document": retrieved[0],
            "actual_rank": actual_rank,
            "hit1": hit1,
            "hit3": hit3,
            "reciprocal_rank": reciprocal_rank,
            "precision3": precision3,
            "top_score": results[0]["similarity_score"]
        })

        print(
            f"[{index:02d}/{len(TEST_QUERIES)}] "
            f"Expected: {expected} | "
            f"Predicted: {retrieved[0]} | "
            f"Rank: {actual_rank}"
        )

    df = pd.DataFrame(records)

    print("\n--- SENTINEL AI RETRIEVAL EVALUATION ---")

    print("Total queries:", len(df))
    print(f"Hit@1: {df['hit1'].mean() * 100:.2f}%")
    print(f"Hit@3: {df['hit3'].mean() * 100:.2f}%")
    print(f"MRR: {df['reciprocal_rank'].mean():.4f}")
    print(f"Precision@3: {df['precision3'].mean() * 100:.2f}%")

    summary = df.groupby("expected_document").agg(
        queries=("query", "count"),
        hit1=("hit1", "mean"),
        hit3=("hit3", "mean"),
        mrr=("reciprocal_rank", "mean"),
        precision3=("precision3", "mean")
    )

    print("\nPerformance by document:")
    print(summary.round(4))

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    df.to_csv(
        REPORTS_DIR / "retrieval_results.csv",
        index=False
    )

    summary.to_csv(
        REPORTS_DIR / "retrieval_by_document.csv"
    )

    print("\nRetrieval evaluation completed successfully!")


if __name__ == "__main__":
    evaluate_retrieval()
