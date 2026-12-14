"""Test setup: everything external is mocked.

- sentence_transformers is replaced by a stub, so no Hugging Face model is downloaded or called.
- chromadb is replaced by an in-memory stub, so no vector store is created on disk.
- requests.post is blocked, so no test can reach the Gemini API or any other host.
- MongoDB is never contacted: the LLM switch and usage counter are patched per test.
"""
import os
import sys
import types
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("MONGODB_URL", "mongodb://localhost:27017")
os.environ["LLM_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"


class FakeSentenceTransformer:
    instances = []

    def __init__(self, name, *args, **kwargs):
        self.name = name
        FakeSentenceTransformer.instances.append(self)

    def encode(self, texts, *args, **kwargs):
        import numpy as np
        return np.zeros((len(texts), 4))


class FakeCollection:
    def __init__(self):
        self.documents = []
        self.metadata = {}

    def count(self):
        return len(self.documents)

    def query(self, **kwargs):
        return {"documents": [[]]}

    def get(self):
        return {"ids": []}

    def add(self, **kwargs):
        self.documents.extend(kwargs.get("documents", []))

    def delete(self, **kwargs):
        self.documents = []

    def modify(self, metadata=None):
        self.metadata = metadata or {}


class FakeChromaClient:
    def __init__(self, *args, **kwargs):
        self.collection = FakeCollection()

    def get_or_create_collection(self, name, **kwargs):
        return self.collection


sys.modules["sentence_transformers"] = types.SimpleNamespace(SentenceTransformer=FakeSentenceTransformer)
sys.modules["chromadb"] = types.SimpleNamespace(PersistentClient=FakeChromaClient)


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Fail loudly if any code tries a real HTTP request."""
    import requests

    def blocked(*args, **kwargs):
        raise AssertionError("Live network call attempted in a test")

    monkeypatch.setattr(requests, "post", blocked)
    monkeypatch.setattr(requests, "get", blocked)


@pytest.fixture
def notes():
    """Course-note chunks in the same shape the knowledge base returns."""
    return {
        "Loops": [
            "Loops execute a block of code repeatedly. A for loop iterates over items in an iterable: "
            "for number in range(5): print(number) The range(5) function produces values from 0 to 4. "
            "A while loop repeats as long as its condition is True."
        ],
        "Functions": [
            "Functions are reusable blocks of code defined with the def keyword. A function can take "
            "parameters and return a value with the return statement. Calling a function runs its body."
        ],
        "Variables": [
            "Variables are names used to store references to data values in Python. Python is dynamically "
            "typed, so explicit type declarations are not required. The type() function returns the type of an object."
        ],
    }


@pytest.fixture
def report():
    return {
        "overall_score": 50,
        "topic_performance": [
            {"topic": "Variables", "score": 100, "total_questions": 1, "correct_answers": 1},
            {"topic": "Loops", "score": 0, "total_questions": 1, "correct_answers": 0},
            {"topic": "Functions", "score": 50, "total_questions": 2, "correct_answers": 1},
        ],
        "weak_topics": ["Loops"],
        "strong_topics": ["Variables"],
    }


@pytest.fixture
def planner(monkeypatch):
    """The curriculum planner module with the LLM switched off by default."""
    from backend.app.agents import curriculum_planner

    monkeypatch.setattr(curriculum_planner, "llm_enabled", lambda: False)
    return curriculum_planner


@pytest.fixture
def fake_llm(monkeypatch, planner):
    """Switch the LLM on and answer with a canned reply. Returns the list of prompts sent."""
    sent = []

    def install(reply):
        def fake_generate_json(system_prompt, user_prompt):
            sent.append({"system": system_prompt, "user": user_prompt})
            if isinstance(reply, Exception):
                raise reply
            return reply

        monkeypatch.setattr(planner, "llm_enabled", lambda: True)
        monkeypatch.setattr(planner, "generate_json", fake_generate_json)
        return sent

    return install
