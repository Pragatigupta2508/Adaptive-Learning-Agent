from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import logging
import re
import threading
import time

import chromadb
import requests
from sentence_transformers import SentenceTransformer

from backend.app.core.config import DEFAULT_COURSE_ID, settings

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MATERIALS_DIR = PROJECT_ROOT / "data" / "course_materials"
DB_DIR = PROJECT_ROOT / "data" / "chroma_db"

COLLECTION_NAME = "course_materials"

# The vector store and embedding model load lazily, on first use. If either
# fails (for example the model download from Hugging Face is unavailable) the
# app still starts: retrieval raises, the workflow treats that as "no notes",
# and plans fall back to rules with objectives marked unavailable.
_store = {"collection": None, "model": None, "failed_at": None}
_STORE_RETRY_SECONDS = 300
_store_lock = threading.Lock()


def _load_store():
    with _store_lock:
        if _store["collection"] is not None and _store["model"] is not None:
            return _store["collection"], _store["model"]
        if _store["failed_at"] and time.monotonic() - _store["failed_at"] < _STORE_RETRY_SECONDS:
            raise RuntimeError("Knowledge base unavailable; retrying later.")
        try:
            if _store["collection"] is None:
                client = chromadb.PersistentClient(path=str(DB_DIR))
                _store["collection"] = client.get_or_create_collection(name=COLLECTION_NAME)
            if _store["model"] is None:
                _store["model"] = SentenceTransformer(settings.EMBEDDING_MODEL)
        except Exception:
            _store["failed_at"] = time.monotonic()
            raise
        _store["failed_at"] = None
        return _store["collection"], _store["model"]


def get_collection():
    return _load_store()[0]


def get_embedding_model():
    return _load_store()[1]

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

    collection, embedding_model = _load_store()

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
    collection = get_collection()
    stored = (collection.metadata or {}).get("fingerprint")

    if collection.count() == 0 or stored != materials_fingerprint():
        return ingest_materials(), True

    return collection.count(), False


def retrieve_context(query, topic=None, course_id=None, n_results=3):
    collection, embedding_model = _load_store()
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


# ---------------------------------------------------------------------------
# LLM generation (the "G" in RAG)
#
# One small request per plan, never per topic. Answers are cached, requests
# are spaced out and counted against a daily cap stored in MongoDB, so the
# free tier is never exhausted. Any failure returns None and the agents fall
# back to their rule-based wording.
# ---------------------------------------------------------------------------

logger = logging.getLogger(__name__)

_llm_lock = threading.Lock()
_llm_cache = OrderedDict()
_LLM_CACHE_SIZE = 256
_last_request_at = 0.0
_local_usage = {"day": None, "count": 0}


LLM_MODES = ("llm", "rules")


def llm_key_configured():
    return bool(settings.LLM_API_KEY.strip())


def get_llm_mode():
    """Mode chosen in the admin panel: "llm" (LLM with rule fallback) or "rules" (rules only)."""
    try:
        from backend.app.database.mongodb import app_settings_collection

        record = app_settings_collection.find_one({"_id": "llm"}) or {}
        mode = record.get("mode")
        return mode if mode in LLM_MODES else "llm"
    except Exception:
        return "llm"


def set_llm_mode(mode):
    if mode not in LLM_MODES:
        raise ValueError(f"Unknown LLM mode: {mode}")
    from backend.app.database.mongodb import app_settings_collection

    app_settings_collection.update_one(
        {"_id": "llm"},
        {"$set": {"mode": mode, "updated_at": datetime.now(timezone.utc)}},
        upsert=True
    )
    return mode


def llm_enabled():
    return llm_key_configured() and get_llm_mode() == "llm"


def _reserve_daily_request():
    """Count one request against today's cap. Returns False when the cap is reached."""
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    cap = settings.LLM_MAX_REQUESTS_PER_DAY

    try:
        from backend.app.database.mongodb import llm_usage_collection
        from pymongo import ReturnDocument

        record = llm_usage_collection.find_one_and_update(
            {"_id": day},
            {"$inc": {"count": 1}},
            upsert=True,
            return_document=ReturnDocument.AFTER
        )
        return record["count"] <= cap
    except Exception:
        # Database unavailable: fall back to an in-process counter.
        if _local_usage["day"] != day:
            _local_usage.update(day=day, count=0)
        _local_usage["count"] += 1
        return _local_usage["count"] <= cap


def _extract_json(text):
    text = (text or "").strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        return json.loads(text[start:end + 1])
    except ValueError:
        return None


def generate_json(system_prompt, user_prompt):
    """Ask the LLM for a JSON object. Returns a dict, or None if unavailable."""
    global _last_request_at

    if not llm_enabled():
        return None

    key = hashlib.sha256(f"{settings.LLM_MODEL}|{system_prompt}|{user_prompt}".encode("utf-8")).hexdigest()

    with _llm_lock:
        if key in _llm_cache:
            _llm_cache.move_to_end(key)
            return _llm_cache[key]

        if not _reserve_daily_request():
            logger.warning("LLM daily request cap reached; using rule-based output.")
            return None

        # Space requests out to stay under the per-minute limit.
        wait = settings.LLM_MIN_SECONDS_BETWEEN_REQUESTS - (time.monotonic() - _last_request_at)
        if wait > 0:
            time.sleep(wait)
        _last_request_at = time.monotonic()

        try:
            response = requests.post(
                settings.LLM_BASE_URL.rstrip("/") + "/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.LLM_API_KEY.strip()}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": settings.LLM_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    "temperature": 0.4,
                    "max_tokens": settings.LLM_MAX_OUTPUT_TOKENS
                },
                timeout=settings.LLM_TIMEOUT_SECONDS
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
        except Exception as error:
            logger.warning("LLM request failed (%s); using rule-based output.", error)
            return None

        result = _extract_json(content)
        if result is None:
            logger.warning("LLM returned no valid JSON; using rule-based output.")
            return None

        _llm_cache[key] = result
        if len(_llm_cache) > _LLM_CACHE_SIZE:
            _llm_cache.popitem(last=False)
        return result
