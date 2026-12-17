
import os
import redis

from langchain_core.globals import set_llm_cache
from langchain_community.cache import (
    RedisCache,
    InMemoryCache
)


_cache_configured = False


def configure_llm_cache():
    """
    Configure Redis as the global LangChain LLM cache.

    If Redis is unavailable, fall back to InMemoryCache.
    """

    global _cache_configured

    if _cache_configured:
        return

    redis_url = os.getenv(
        "REDIS_URL",
        "redis://localhost:6379/0"
    )

    ttl = int(
        os.getenv("REDIS_CACHE_TTL", "3600")
    )

    try:
        redis_client = redis.Redis.from_url(
            redis_url,
            decode_responses=False,
            socket_connect_timeout=3,
            socket_timeout=3
        )

        # Verify Redis connectivity.
        redis_client.ping()

        # Configure LangChain Redis cache.
        set_llm_cache(
            RedisCache(
                redis_=redis_client,
                ttl=ttl
            )
        )

        _cache_configured = True

        print("Redis LLM cache connected successfully.")

    except Exception as exc:

        print(
            f"Redis connection failed: {exc}"
        )

        print(
            "Falling back to in-memory LLM cache."
        )

        set_llm_cache(InMemoryCache())

        _cache_configured = True
