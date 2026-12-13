from pathlib import Path
import hashlib
import re

import chromadb
from sentence_transformers import SentenceTransformer

from backend.app.core.config import DEFAULT_COURSE_ID, settings

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MATERIALS_DIR = PROJECT_ROOT / "data" / "course_materials"
DB_DIR = PROJECT_ROOT / "data" / "chroma_db"

COLLECTION_NAME = "course_materials"

client = chromadb.PersistentClient(path=str(DB_DIR))
collection = client.get_or_create_collection(name=COLLECTION_NAME)
embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL)

COURSE_PATTERN = r"(?im)^COURSE\s*:\s*([a-z0-9_]+)\b.*$"
TOPIC_PATTERN = r"(?im)^TOPIC\s+\d+\s*:\s*(.+?)\s*$"

# Long-form headings in the material that map to a short catalog topic name.
TOPIC_ALIASES = {
    "variables and data types": "variables",
    "object-oriented programming": "oop",
    "object oriented programming": "oop",
}


def normalize_topic(topic_name):
    name = topic_name.strip().lower()
    return TOPIC_ALIASES.get(name, name)


def split_into_sections(text, pattern):
    """Split text on heading lines matched by pattern -> [(heading, body)]."""
    matches = list(re.finditer(pattern, text))
    sections = []

    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        content = text[start:end].strip()

        if content:
            sections.append((match.group(1).strip(), content))

    return sections


def split_into_topic_sections(text):
    return split_into_sections(text, TOPIC_PATTERN)


def split_into_courses(text):
    """Return [(course_id, course_text)]. Files without COURSE headings belong to the default course."""
    courses = split_into_sections(text, COURSE_PATTERN)
    return [(cid.lower(), body) for cid, body in courses] or [(DEFAULT_COURSE_ID, text)]


def chunk_text(text, chunk_size=180, overlap=30):
    words = text.split()
    chunks = []

    step = chunk_size - overlap

    for start in range(0, len(words), step):
        chunk = words[start:start + chunk_size]
        if chunk:
            chunks.append(" ".join(chunk))

    return chunks


def material_files():
    return sorted(MATERIALS_DIR.glob("*.txt"))


def materials_fingerprint():
    """Hash of every material file, used to detect when the vector store is stale."""
    digest = hashlib.sha256()

    for file_path in material_files():
        digest.update(file_path.name.encode("utf-8"))
        digest.update(file_path.read_bytes())

    return digest.hexdigest()


def ingest_materials():
    files = material_files()

    if not files:
        raise FileNotFoundError(
            f"No .txt files found in {MATERIALS_DIR}"
        )

    # Rebuild the collection so edited or removed material never lingers.
    if collection.count() > 0:
        collection.delete(ids=collection.get()["ids"])

    all_ids = []
    all_documents = []
    all_metadatas = []

    for file_path in files:
        text = file_path.read_text(encoding="utf-8")

        for course_id, course_text in split_into_courses(text):
            for topic_name, section_text in split_into_topic_sections(course_text):
                topic = normalize_topic(topic_name)

                for index, chunk in enumerate(chunk_text(section_text)):
                    all_ids.append(
                        f"{course_id}_{topic.replace(' ', '_')}_{index}"
                    )
                    all_documents.append(chunk)
                    all_metadatas.append({
                        "source": file_path.name,
                        "course": course_id,
                        "topic": topic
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

    collection.modify(metadata={"fingerprint": materials_fingerprint()})

    return collection.count()


def ensure_knowledge_base():
    """Ingest course material if the store is empty or the material has changed.

    Returns (chunk_count, rebuilt).
    """
    stored = (collection.metadata or {}).get("fingerprint")

    if collection.count() == 0 or stored != materials_fingerprint():
        return ingest_materials(), True

    return collection.count(), False


def retrieve_context(query, topic=None, course_id=None, n_results=3):
    query_embedding = embedding_model.encode([query]).tolist()

    filters = []

    if course_id:
        filters.append({"course": course_id})

    if topic:
        filters.append({"topic": normalize_topic(topic)})

    search_args = {
        "query_embeddings": query_embedding,
        "n_results": n_results
    }

    if len(filters) == 1:
        search_args["where"] = filters[0]
    elif filters:
        search_args["where"] = {"$and": filters}

    return collection.query(**search_args)
