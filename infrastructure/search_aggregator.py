import logging
from urllib.parse import urlparse

from domain.ports import SearchPort


logger = logging.getLogger(__name__)


class SearchAggregator(SearchPort):
    """Combine and rank results from multiple search providers."""

    def __init__(
        self,
        search_adapters: list[SearchPort],
    ):
        self.search_adapters = search_adapters

    def search(
        self,
        company_name: str,
        company_domain: str | None = None,
        query: str | None = None,
    ) -> list[dict]:

        results = []
        seen_urls = set()

        for adapter in self.search_adapters:

            adapter_name = adapter.__class__.__name__

            try:

                adapter_results = adapter.search(
                    company_name=company_name,
                    company_domain=company_domain,
                    query=query,
                )

                logger.info(
                    "%s returned %d results",
                    adapter_name,
                    len(adapter_results),
                )

                for result in adapter_results:

                    url = result.get(
                        "url",
                        "",
                    )

                    if not url or url in seen_urls:
                        continue

                    seen_urls.add(url)

                    results.append(
                        result
                    )

            except Exception as e:

                logger.exception(
                    "%s failed: %s",
                    adapter_name,
                    e,
                )

        ranked_results = self._rank_results(
            results=results,
            company_name=company_name,
            company_domain=company_domain,
            query=query,
        )

        logger.info(
            "SearchAggregator collected %d unique results",
            len(results),
        )

        logger.info(
            "Returning top %d ranked results",
            min(len(ranked_results), 10),
        )

        return ranked_results[:10]

    def _rank_results(
        self,
        results: list[dict],
        company_name: str,
        company_domain: str | None,
        query: str | None,
    ) -> list[dict]:

        for result in results:

            score = self._calculate_score(
                result=result,
                company_name=company_name,
                company_domain=company_domain,
                query=query,
            )

            result["score"] = score

        results.sort(
            key=lambda item: item.get(
                "score",
                0,
            ),
            reverse=True,
        )

        for result in results:

            logger.info(
                "Ranked result score=%d url=%s",
                result.get("score", 0),
                result.get("url"),
            )

        return results

    def _calculate_score(
        self,
        result: dict,
        company_name: str,
        company_domain: str | None,
        query: str | None,
    ) -> int:

        score = 0

        title = (
            result.get("title")
            or ""
        ).lower()

        snippet = (
            result.get("snippet")
            or ""
        ).lower()

        url = (
            result.get("url")
            or ""
        ).lower()

        company = company_name.lower()

        # -------------------------------------------------
        # 1. Official company domain
        # -------------------------------------------------

        if company_domain:

            domain = company_domain.lower()

            parsed = urlparse(url)

            hostname = (
                parsed.hostname
                or ""
            ).lower()

            if hostname == domain:
                score += 50

            elif hostname.endswith(
                "." + domain
            ):
                score += 40

        # -------------------------------------------------
        # 2. Company name relevance
        # -------------------------------------------------

        if company in title:
            score += 20

        if company in snippet:
            score += 10

        # -------------------------------------------------
        # 3. Query keyword relevance
        # -------------------------------------------------

        if query:

            query_words = {
                word.lower()
                for word in query.split()
                if len(word) >= 4
            }

            text = (
                title
                + " "
                + snippet
                + " "
                + url
            )

            for word in query_words:

                if word in text:
                    score += 2

        # -------------------------------------------------
        # 4. High-value official pages
        # -------------------------------------------------

        important_terms = {
            "annual report": 20,
            "investor": 15,
            "about": 12,
            "news": 10,
            "careers": 15,
            "jobs": 15,
            "ai": 8,
            "cloud": 8,
            "security": 8,
            "technology": 8,
        }

        for term, points in important_terms.items():

            if term in title:
                score += points

            elif term in url:
                score += points // 2

        # -------------------------------------------------
        # 5. Penalize weak / generic sources
        # -------------------------------------------------

        weak_domains = [
            "pinterest.com",
            "facebook.com",
            "instagram.com",
            "youtube.com",
            "reddit.com",
        ]

        for weak_domain in weak_domains:

            if weak_domain in url:
                score -= 20

        return score