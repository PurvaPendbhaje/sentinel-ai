
from pathlib import Path

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[1]

KNOWLEDGE_BASE_DIR = PROJECT_ROOT / "knowledge_base"


def load_documents():

    documents = []

    # Check whether the knowledge base exists
    if not KNOWLEDGE_BASE_DIR.is_dir():
        raise FileNotFoundError(
            "Knowledge base directory not found"
        )

    # Find all Markdown documents
    files = sorted(KNOWLEDGE_BASE_DIR.glob("*.md"))

    if not files:
        raise ValueError(
            "No Markdown documents found"
        )

    for file_path in files:

        # Read document content
        content = file_path.read_text(
            encoding="utf-8"
        ).strip()

        # Skip empty documents
        if not content:
            print("Skipping empty file:", file_path.name)
            continue

        # Extract document title
        title = content.splitlines()[0].lstrip("# ").strip()

        # Create structured document
        document = {
            "document_id": file_path.stem,
            "content": content,
            "metadata": {
                "title": title,
                "filename": file_path.name,
                "source": file_path.relative_to(
                    PROJECT_ROOT
                ).as_posix()
            }
        }

        documents.append(document)

    if not documents:
        raise ValueError("No non-empty documents found")

    return documents


if __name__ == "__main__":

    documents = load_documents()

    print("\n--- SENTINEL AI KNOWLEDGE BASE ---")

    print("Total documents loaded:", len(documents))

    for index, doc in enumerate(documents, start=1):

        print("\nDocument:", index)
        print("ID:", doc["document_id"])
        print("Title:", doc["metadata"]["title"])
        print("Source:", doc["metadata"]["source"])
        print("Characters:", len(doc["content"]))
        print("Words:", len(doc["content"].split()))

    print("\nDocument loading completed successfully!")
