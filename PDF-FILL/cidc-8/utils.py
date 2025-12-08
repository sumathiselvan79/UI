import os
import yaml
from pathlib import Path

# HuggingFace imports
from transformers import pipeline, set_seed
from sentence_transformers import SentenceTransformer

# Neo4j import
from neo4j import GraphDatabase, Driver

# Load configuration (model names, device, Neo4j connection)
CONFIG_PATH = Path(__file__).parent / "config.yaml"

def load_config():
    """Load the YAML configuration file."""
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

# ---------- Completion (LLM) ----------
_completion_pipe = None

def get_completion_pipe():
    """Initialize and return a text‑to‑text generation pipeline (Flan‑T5)."""
    global _completion_pipe
    if _completion_pipe is None:
        cfg = load_config()
        model_name = cfg.get("hf_completion_model", "google/flan-t5-base")
        device = cfg.get("device", "cpu")
        _completion_pipe = pipeline(
            "text2text-generation",
            model=model_name,
            device=0 if device == "cuda" else -1,
        )
        set_seed(42)
    return _completion_pipe

def hf_completion(prompt: str) -> str:
    """Generate a short completion using the Flan‑T5 model."""
    pipe = get_completion_pipe()
    result = pipe(prompt, max_new_tokens=64, do_sample=True, temperature=0.7)
    return result[0]["generated_text"].strip()

# ---------- Zero‑shot classification for domain inference ----------
_zero_shot_pipe = None

def get_zero_shot_pipe():
    """Initialize a zero‑shot classification pipeline (BART‑MNLI)."""
    global _zero_shot_pipe
    if _zero_shot_pipe is None:
        cfg = load_config()
        device = cfg.get("device", "cpu")
        _zero_shot_pipe = pipeline(
            "zero-shot-classification",
            model="facebook/bart-large-mnli",
            device=0 if device == "cuda" else -1,
        )
    return _zero_shot_pipe

def zero_shot_classify(text: str, candidate_labels: list) -> str:
    """Return the top label from zero‑shot classification."""
    pipe = get_zero_shot_pipe()
    result = pipe(text, candidate_labels=candidate_labels)
    return result["labels"][0]

# Compatibility wrappers used by the pipeline code
def gemini_completion(prompt: str, _api_key: str = None) -> str:
    """Use zero‑shot classification to infer the domain from a prompt.
    The prompt contains field identifiers; we classify the identifiers part.
    """
    # Extract the part after the colon if present (the list of identifiers)
    text = prompt.split(":", 1)[1].strip() if ":" in prompt else prompt
    candidate_labels = [
        "healthcare",
        "finance",
        "education",
        "insurance",
        "legal",
        "government",
        "retail",
        "technology",
        "other",
    ]
    return zero_shot_classify(text, candidate_labels)

def gemini_embedding(text: str, _api_key: str = None) -> list:
    """Compatibility shim – returns an embedding via SentenceTransformer."""
    return hf_embedding(text)

# ---------- Embedding ----------
_embedding_model = None

def get_embedding_model():
    """Initialize and return the SentenceTransformer embedding model."""
    global _embedding_model
    if _embedding_model is None:
        cfg = load_config()
        embed_name = cfg.get("hf_embedding_model", "sentence-transformers/all-MiniLM-L6-v2")
        _embedding_model = SentenceTransformer(embed_name)
    return _embedding_model

def hf_embedding(text: str) -> list:
    model = get_embedding_model()
    return model.encode(text).tolist()

# ---------- Neo4j helpers ----------
def get_neo4j_driver(uri: str, user: str, password: str) -> Driver:
    return GraphDatabase.driver(uri, auth=(user, password))

# Placeholder RAG functions (kept for API compatibility)
def upsert_rag_chunk(driver: Driver, chunk_id: str, text: str, domain: str, source_file: str):
    with driver.session() as session:
        session.run(
            "MERGE (c:Chunk {id: $cid}) SET c.text = $txt, c.domain = $dom, c.source = $src",
            cid=chunk_id,
            txt=text,
            dom=domain,
            src=source_file,
        )

def upsert_field_mapping(driver: Driver, field_name: str, domain: str):
    with driver.session() as session:
        session.run(
            "MERGE (f:Field {name: $fname}) MERGE (d:Domain {name: $dname}) MERGE (f)-[:BELONGS_TO]->(d)",
            fname=field_name,
            dname=domain,
        )
