import logging

from config import SERPAPI_API_KEY
from serpapi import GoogleSearch

from domain.ports import SearchPort


logger = logging.getLogger(__name__)


class SerpSearchAdapter(SearchPort):
    """
    Search adapter using SerpAPI.

    The LLM-provided query is treated as the primary
    research intent.
    """

    def search(
        self,
        company_name: str,
        company_domain: str | None = None,
        query: str | None = None,
    ) -> list[dict]:

        queries = []

        # -------------------------------------------------
        # PRIMARY AGENT QUERY
        # -------------------------------------------------

        if query:

            queries.append(
                f"{company_name} {query}"
            )

        # -------------------------------------------------
        # DOMAIN-SPECIFIC SEARCH
        # -------------------------------------------------

        if company_domain:

            if query:

                queries.append(
                    f"site:{company_domain} {query}"
                )

            else:

                queries.append(
                    f"site:{company_domain}"
                )

        # -------------------------------------------------
        # FALLBACK QUERIES
        # -------------------------------------------------

        if not query:

            queries.extend(
                [
                    f"{company_name} company overview",
                    f"{company_name} products services",
                    f"{company_name} latest news",
                    f"{company_name} funding",
                ]
            )

        results = []

        seen_urls = set()

        for search_query in queries:

            logger.info(
                "SerpAPI query: %s",
                search_query,
            )

            try:

                search = GoogleSearch(
                    {
                        "q": search_query,
                        "api_key": SERPAPI_API_KEY,
                        "num": 5,
                    }
                )

                data = search.get_dict()

            except Exception:

                logger.exception(
                    "SerpAPI search failed for query: %s",
                    search_query,
                )

                continue

            for item in data.get(
                "organic_results",
                [],
            ):

                url = item.get(
                    "link",
                    "",
                )

                if not url:
                    continue

                if url in seen_urls:
                    continue

                seen_urls.add(
                    url
                )

                results.append(
                    {
                        "title": item.get(
                            "title",
                            "",
                        ),
                        "url": url,
                        "snippet": item.get(
                            "snippet",
                            "",
                        ),
                        "source": "serpapi",
                        "query": search_query,
                    }
                )

        logger.info(
            "SerpSearchAdapter returned %d results",
            len(results),
        )

        return results