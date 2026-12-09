
from pathlib import Path
import re

import chromadb
from sentence_transformers import SentenceTransformer

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MATERIALS_DIR = PROJECT_ROOT / "data" / "course_materials"
DB_DIR = PROJECT_ROOT / "data" / "chroma_db"

client = chromadb.PersistentClient(path=str(DB_DIR))
collection = client.get_or_create_collection(
    name="python_course_materials"
)
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")


def split_into_topic_sections(text):
    pattern = r"(?im)^TOPIC\s+\d+\s*:\s*(.+?)\s*$"
    matches = list(re.finditer(pattern, text))

    sections = []

    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)

        topic_name = match.group(1).strip()
        content = text[start:end].strip()

        if content:
            sections.append((topic_name, content))

    return sections


def chunk_text(text, chunk_size=180, overlap=30):
    words = text.split()
    chunks = []

    step = chunk_size - overlap

    for start in range(0, len(words), step):
        chunk = words[start:start + chunk_size]
        if chunk:
            chunks.append(" ".join(chunk))

    return chunks
def normalize_topic(topic_name):
    name = topic_name.strip().lower()

    aliases = {
        "variables and data types": "variables",
        "object-oriented programming": "oop",
        "object oriented programming": "oop"
    }

    return aliases.get(name, name)

def ingest_materials():
    files = list(MATERIALS_DIR.glob("*.txt"))

    if not files:
        raise FileNotFoundError(
            f"No .txt files found in {MATERIALS_DIR}"
        )

    # Rebuild the collection to remove old, non-topic-aware chunks.
    if collection.count() > 0:
        collection.delete(ids=collection.get()["ids"])

    all_ids = []
    all_documents = []
    all_metadatas = []

    for file_path in files:
        text = file_path.read_text(encoding="utf-8")
        sections = split_into_topic_sections(text)

        for topic_name, section_text in sections:
            chunks = chunk_text(section_text)

            for index, chunk in enumerate(chunks):
                all_ids.append(
                    f"{file_path.stem}_{topic_name.lower().replace(' ', '_')}_{index}"
                )
                all_documents.append(chunk)
                all_metadatas.append({
                    "source": file_path.name,
                    "topic": normalize_topic(topic_name)
                })

    if not all_documents:
        raise ValueError(
            "No topic sections found. Check that the material uses headings like TOPIC 1: VARIABLES."
        )

    embeddings = embedding_model.encode(all_documents).tolist()

    collection.add(
        ids=all_ids,
        documents=all_documents,
        embeddings=embeddings,
        metadatas=all_metadatas
    )

    return collection.count()


def retrieve_context(query, topic=None, n_results=3):
    query_embedding = embedding_model.encode([query]).tolist()

    search_args = {
        "query_embeddings": query_embedding,
        "n_results": n_results
    }

    if topic:
        search_args["where"] = {"topic": topic.strip().lower()}

    return collection.query(**search_args)
