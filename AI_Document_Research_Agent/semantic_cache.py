
import os
import re
import json
import uuid
import hashlib

import numpy as np
import redis

from functools import lru_cache
from sentence_transformers import SentenceTransformer


REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://localhost:6379/0"
)

SEMANTIC_CACHE_TTL = int(
    os.getenv("SEMANTIC_CACHE_TTL", "3600")
)

SIMILARITY_THRESHOLD = float(
    os.getenv("SEMANTIC_SIMILARITY_THRESHOLD", "0.93")
)

CACHE_PREFIX = "pai:semantic:"


@lru_cache(maxsize=1)
def get_embedding_model():
    """
    Load the local embedding model only once.
    """

    return SentenceTransformer(
        "sentence-transformers/all-MiniLM-L6-v2",
        device="cpu"
    )


@lru_cache(maxsize=1)
def get_redis_client():
    return redis.Redis.from_url(
        REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=3,
        socket_timeout=3
    )


def create_embedding(question):
    """
    Convert a question into a normalized semantic vector.
    """

    model = get_embedding_model()

    embedding = model.encode(
        question,
        normalize_embeddings=True
    )

    return embedding.astype(np.float32)


def get_important_tokens(question):
    """
    Extract numbers, years, dates and financial-year
    identifiers to prevent unsafe semantic matches.
    """

    return set(
        re.findall(
            r"\b(?:fy\s*)?\d{2,4}(?:[-/]\d{2,4})?\b",
            question.lower()
        )
    )


def create_context_fingerprint(documents):
    """
    Generate a fingerprint from the retrieved,
    reranked document chunks and their metadata.
    """

    context_items = []

    for doc in documents:

        context_items.append({
            "content": doc.page_content,
            "source": doc.metadata.get("source", ""),
            "metadata": doc.metadata
        })

    context_json = json.dumps(
        context_items,
        sort_keys=True,
        default=str
    )

    return hashlib.sha256(
        context_json.encode("utf-8")
    ).hexdigest()



def find_semantic_cache(question, documents):
    """
    Find a semantically similar cached question
    with exactly matching retrieved document context.
    """

    try:
        client = get_redis_client()
        client.ping()

        query_embedding = create_embedding(question)
        query_tokens = get_important_tokens(question)

        context_fingerprint = create_context_fingerprint(
            documents
        )

        best_score = -1
        best_result = None

        for key in client.scan_iter(
            match=f"{CACHE_PREFIX}*",
            count=100
        ):
            cached_data = client.get(key)

            if not cached_data:
                continue

            # Step 1: Parse cached JSON.
            try:
                entry = json.loads(cached_data)

            except (json.JSONDecodeError, TypeError) as e:
                print("Invalid semantic cache JSON:", repr(e))
                continue

            # Step 2: Validate the cached entry.
            try:
                if (
                    entry.get("context_fingerprint")
                    != context_fingerprint
                ):
                    continue

                if (
                    set(entry.get("important_tokens", []))
                    != query_tokens
                ):
                    continue

                cached_embedding = np.asarray(
                    entry["embedding"],
                    dtype=np.float32
                )

                if cached_embedding.shape != query_embedding.shape:
                    continue

                # Step 3: Calculate cosine similarity.
                similarity = float(
                    np.dot(
                        query_embedding,
                        cached_embedding
                    )
                )

                if similarity > best_score:
                    best_score = similarity
                    best_result = entry["result"]

            except (
                ValueError,
                KeyError,
                TypeError,
                AttributeError
            ) as e:
                print("Invalid semantic cache entry:", repr(e))
                continue

        # Step 4: Return matching cached result.
        if (
            best_result is not None
            and best_score >= SIMILARITY_THRESHOLD
        ):
            print(
                f"Semantic cache HIT: {best_score:.4f}"
            )
            return best_result

        print(
            f"Semantic cache MISS: {best_score:.4f}"
        )

        return None

    except Exception as exc:
        print(
            f"Semantic cache lookup failed: {repr(exc)}"
        )
        return None



def save_semantic_cache(
    question,
    documents,
    result
):
    """
    Save a question, embedding, context fingerprint
    and complete answer result in Redis.
    """

    try:

        client = get_redis_client()

        client.ping()

        embedding = create_embedding(question)

        context_fingerprint = create_context_fingerprint(
            documents
        )

        entry = {
            "question": question,
            "embedding": embedding.tolist(),
            "important_tokens": list(
                get_important_tokens(question)
            ),
            "context_fingerprint": context_fingerprint,
            "result": result
        }

        key = (
            CACHE_PREFIX
            + context_fingerprint[:16]
            + ":"
            + str(uuid.uuid4())
        )

        client.set(
            key,
            json.dumps(entry, default=str),
            ex=SEMANTIC_CACHE_TTL
        )

        print("Semantic cache entry saved.")

    except Exception as exc:

        print(
            f"Semantic cache save failed: {exc}"
        )
