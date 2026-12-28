# modules/config.py
"""Central configuration. Every value can be overridden with an environment
variable (or a `.env` file loaded by the entry points)."""
import os
from dataclasses import dataclass, field
from typing import List

# Curated veterinary sources indexed into the RAG knowledge base.
KNOWLEDGE_BASE_URLS: List[str] = [
    "https://www.avma.org/dog-health/",
    "https://bondvet.com/blog/why-is-my-dog-throwing-up",  # vomiting
    "https://www.petmd.com/dog/symptoms/dog-diarrhea",  # diarrhea
    "https://bondvet.com/blog/kennel-cough-in-dogs",  # cough
    "https://www.vet.cornell.edu/departments-centers-and-institutes/riney-canine-health-center/canine-health-topics/recognizing-and-responding-canine-respiratory-distress",  # breathing
    "https://www.petmd.com/dog/symptoms/why-is-my-dog-limping",  # limping
    "https://www.petmd.com/dog/symptoms/lethargy-in-dogs",  # lethargy
    "https://www.petmd.com/blogs/thedailyvet/dr-coates/2016/april/fly-biting-it-seizure-or-digestive-disorder-33881",  # seizure
    "https://www.petmd.com/dog/general-health/dog-eye-discharge",  # eye
    "https://www.petmd.com/dog/general-health/signs-of-dog-ear-infection",  # ear
    "https://www.petmd.com/dog/conditions/systemic/heatstroke-dogs",  # heatstroke
    "https://www.petmd.com/dog/general-health/do-dogs-sweat",  # temperature
    "https://www.petmd.com/dog/symptoms/is-my-dog-dehydrated",  # dehydration
    "https://www.petmd.com/dog/general-health/back-pain-in-dogs",  # back pain
    "https://www.petmd.com/dog/general-health/signs-a-dog-is-dying-of-cancer",  # cancer
]


def _env(name: str, default: str) -> str:
    return os.environ.get(name, default)


@dataclass
class Settings:
    summarizer_model: str = field(default_factory=lambda: _env("VET_SUMMARIZER_MODEL", "gpt-4o-mini"))
    triage_model: str = field(default_factory=lambda: _env("VET_TRIAGE_MODEL", "llama-3.3-70b-versatile"))
    embedding_model: str = field(default_factory=lambda: _env("VET_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"))
    persist_dir: str = field(default_factory=lambda: _env("VET_DB_DIR", "vet_db"))
    retriever_k: int = field(default_factory=lambda: int(_env("VET_RETRIEVER_K", "4")))
    chunk_size: int = field(default_factory=lambda: int(_env("VET_CHUNK_SIZE", "600")))
    chunk_overlap: int = field(default_factory=lambda: int(_env("VET_CHUNK_OVERLAP", "80")))
