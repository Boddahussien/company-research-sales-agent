# =========================================================
# infrastructure/cache.py
# =========================================================

"""
In-memory deduplication and caching middleware.

Stores completed research reports keyed by normalized
company identity (name + domain).

For production use, swap this for a Redis-backed
implementation behind the same interface.
"""

import logging
import os
import time

from dotenv import load_dotenv


load_dotenv()

logger = logging.getLogger(__name__)


# Default cache TTL: 24 hours.
CACHE_TTL_SECONDS = int(
    os.getenv(
        "CACHE_TTL_HOURS",
        "24",
    )
) * 3600


class CacheEntry:
    """A single cached research report."""

    __slots__ = (
        "report",
        "timestamp",
        "lookalikes",
    )

    def __init__(
        self,
        report: str,
        lookalikes: list[dict] | None = None,
    ):
        self.report = report
        self.timestamp = time.time()
        self.lookalikes = lookalikes or []


class ResearchCache:
    """
    In-memory TTL cache for completed research reports.

    Thread-safe for the GIL-based async model used
    by FastAPI + uvicorn.
    """

    def __init__(
        self,
        ttl_seconds: int = CACHE_TTL_SECONDS,
    ):
        self._store: dict[str, CacheEntry] = {}
        self._ttl = ttl_seconds

    # -------------------------------------------------
    # Key normalization
    # -------------------------------------------------

    @staticmethod
    def _normalize_key(
        company_name: str,
        company_domain: str | None = None,
    ) -> str:
        """
        Produce a stable cache key from company identity.

        Lowercased and stripped to avoid near-duplicates.
        """

        name = company_name.strip().lower()

        domain = (
            company_domain.strip().lower()
            if company_domain
            else ""
        )

        return f"{name}|{domain}"

    # -------------------------------------------------
    # Public API
    # -------------------------------------------------

    def get(
        self,
        company_name: str,
        company_domain: str | None = None,
    ) -> CacheEntry | None:
        """
        Return the cached entry if it exists and
        has not expired. Otherwise return None.
        """

        key = self._normalize_key(
            company_name,
            company_domain,
        )

        entry = self._store.get(key)

        if entry is None:
            return None

        age = time.time() - entry.timestamp

        if age > self._ttl:

            logger.info(
                "Cache entry expired for %s "
                "(age=%.0fs, ttl=%ds)",
                key,
                age,
                self._ttl,
            )

            del self._store[key]

            return None

        logger.info(
            "Cache hit for %s (age=%.0fs)",
            key,
            age,
        )

        return entry

    def put(
        self,
        company_name: str,
        company_domain: str | None = None,
        report: str = "",
        lookalikes: list[dict] | None = None,
    ) -> None:
        """Store a completed report in the cache."""

        key = self._normalize_key(
            company_name,
            company_domain,
        )

        self._store[key] = CacheEntry(
            report=report,
            lookalikes=lookalikes,
        )

        logger.info(
            "Cached report for %s (%d chars)",
            key,
            len(report),
        )

    def has(
        self,
        company_name: str,
        company_domain: str | None = None,
    ) -> bool:
        """Check if a valid (non-expired) entry exists."""

        return self.get(
            company_name,
            company_domain,
        ) is not None

    @property
    def size(self) -> int:
        """Number of entries currently in the cache."""
        return len(self._store)


# =========================================================
# Singleton instance
# =========================================================

research_cache = ResearchCache()
