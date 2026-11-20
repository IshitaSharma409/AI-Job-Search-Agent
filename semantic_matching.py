"""Local resume and job-description embeddings with ChromaDB retrieval."""

from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Any

import streamlit as st


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
INDEX_PATH = Path(__file__).resolve().parent / ".job_vectors"
COLLECTION_NAME = "india_job_listings"


@st.cache_resource(show_spinner=False)
def _load_embedding_resources():
    """Load the local model and disk-backed vector index once per app process."""
    try:
        import chromadb
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise RuntimeError(
            "Local embedding packages are missing. In the project terminal run: "
            "python -m pip install -r requirements.txt"
        ) from exc

    model = SentenceTransformer(MODEL_NAME, device="cpu")
    client = chromadb.PersistentClient(path=str(INDEX_PATH))
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )
    return model, collection


def _chunks(text: str, words_per_chunk: int = 100) -> list[str]:
    words = re.findall(r"\S+", text or "")
    return [" ".join(words[index:index + words_per_chunk]) for index in range(0, len(words), words_per_chunk)] or [" "]


def _encode_long_texts(model, texts: list[str]):
    """Encode every text chunk, then average and normalize each text vector."""
    import numpy as np

    chunk_groups = [_chunks(text) for text in texts]
    flat_chunks = [chunk for group in chunk_groups for chunk in group]
    vectors = model.encode(
        flat_chunks,
        batch_size=32,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )

    document_vectors = []
    offset = 0
    for group in chunk_groups:
        vector = np.asarray(vectors[offset:offset + len(group)]).mean(axis=0)
        offset += len(group)
        norm = float(np.linalg.norm(vector))
        document_vectors.append(vector / norm if norm else vector)
    return document_vectors


def _job_document(job: dict[str, Any]) -> str:
    return "\n".join(
        str(value)
        for value in (
            job.get("title"),
            job.get("company"),
            job.get("location"),
            job.get("arrangement"),
            job.get("employment"),
            job.get("description"),
        )
        if value
    )


def embed_resume_profile(resume_profile_text: str) -> list[float]:
    """Create the resume query embedding locally before the job-source search."""
    model, _ = _load_embedding_resources()
    return _encode_long_texts(model, [resume_profile_text])[0].tolist()


def semantic_rank_jobs(
    jobs: list[dict[str, Any]],
    resume_embedding: list[float],
) -> list[dict[str, Any]]:
    """Embed fetched job candidates and retrieve them using the resume vector.

    Resume text and its vector stay in memory. ChromaDB stores only the current
    candidate job descriptions and removes vectors from older searches.
    """
    if not jobs:
        return []

    import numpy as np

    model, collection = _load_embedding_resources()
    documents = [_job_document(job) for job in jobs]
    job_vectors = _encode_long_texts(model, documents)
    resume_vector = np.asarray(resume_embedding, dtype=float)

    batch_id = uuid.uuid4().hex
    ids = [str(job.get("id") or f"job-{index}") for index, job in enumerate(jobs)]
    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=[vector.tolist() for vector in job_vectors],
        metadatas=[{"batch_id": batch_id} for _ in jobs],
    )
    result = collection.query(
        query_embeddings=[resume_vector.tolist()],
        n_results=len(jobs),
        where={"batch_id": batch_id},
        include=["distances"],
    )

    id_order = result.get("ids", [[]])[0]
    distances = result.get("distances", [[]])[0]
    by_id = {job_id: job for job_id, job in zip(ids, jobs)}
    ranked = []
    for job_id, distance in zip(id_order, distances):
        job = by_id.get(job_id)
        if job is None:
            continue
        similarity = max(0.0, min(1.0, 1.0 - float(distance)))
        job["semantic_score"] = round(similarity * 100)
        job["score"] = round(0.65 * job["semantic_score"] + 0.35 * job.get("keyword_score", 0))
        job["explanation"] = (
            f"Semantic similarity: {job['semantic_score']}%; "
            f"exact skill matches: {len(job.get('matched_skills', []))}."
        )
        ranked.append(job)

    # Keep the local vector index bounded to the current fetched candidate batch.
    stored = collection.get(include=["metadatas"])
    stale_ids = [
        job_id
        for job_id, metadata in zip(stored.get("ids", []), stored.get("metadatas", []))
        if (metadata or {}).get("batch_id") != batch_id
    ]
    if stale_ids:
        collection.delete(ids=stale_ids)

    ranked.sort(key=lambda item: item["score"], reverse=True)
    return ranked
