
import re

from src.document_loader import load_documents


def chunk_documents(documents):

    chunks = []

    for document in documents:

        content = document["content"]
        document_id = document["document_id"]
        metadata = document["metadata"]

        # Split using Markdown level-2 headings
        sections = re.split(
            r"(?m)^##\s+",
            content
        )

        # First part contains the document title
        for index, section in enumerate(
            sections[1:], start=1
        ):

            section = section.strip()

            if not section:
                continue

            # Separate section heading and body
            lines = section.splitlines()

            heading = lines[0].strip()

            body = "\n".join(lines[1:]).strip()

            if not body:
                continue

            # Preserve document context
            chunk_text = (
                f"{metadata['title']}\n"
                f"{heading}\n\n"
                f"{body}"
            )

            chunk = {
                "chunk_id": f"{document_id}_{index:02d}",

                "content": chunk_text,

                "metadata": {
                    **metadata,
                    "document_id": document_id,
                    "section": heading,
                    "chunk_index": index
                }
            }

            chunks.append(chunk)

    if not chunks:
        raise ValueError("No chunks were generated")

    return chunks


if __name__ == "__main__":

    documents = load_documents()

    chunks = chunk_documents(documents)

    print("\n--- SENTINEL AI TEXT CHUNKING ---")

    print("Total documents:", len(documents))

    print("Total chunks:", len(chunks))

    print("\nGenerated chunks:")

    for chunk in chunks:

        print(
            chunk["chunk_id"],
            "|",
            chunk["metadata"]["section"],
            "| Words:",
            len(chunk["content"].split())
        )

    print("\n--- SAMPLE CHUNK ---")

    print(chunks[0]["content"])

    print("\nMetadata:")

    print(chunks[0]["metadata"])

    print("\nText chunking completed successfully!")
