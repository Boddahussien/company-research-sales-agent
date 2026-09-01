import logging

from config import EXA_API_KEY
from exa_py import Exa

from domain.ports import SearchPort


logger = logging.getLogger(__name__)


class ExaSearchAdapter(SearchPort):
    """Search adapter using Exa with minimum search depth."""

    def __init__(self):
        self.client = Exa(api_key=EXA_API_KEY)

    def search(
        self,
        company_name: str,
        company_domain: str | None = None,
        query: str | None = None,
    ) -> list[dict]:

        if query:
            search_query = f"{company_name} {query}"
        else:
            search_query = company_name
            if company_domain:
                search_query = f"{company_name} {company_domain}"

        logger.info("Exa query: %s", search_query)

        try:
            # خلينا num_results=3 لتطبيق مبدأ الـ Min Effort
            result = self.client.search(
                query=search_query,
                num_results=3,
                type="auto",
                contents={"text": True},
            )
        except Exception:
            logger.exception("Exa search failed for query: %s", search_query)
            return []

        results = []
        for item in result.results:
            results.append({
                "title": getattr(item, "title", "") or "",
                "url": getattr(item, "url", "") or "",
                "snippet": getattr(item, "text", "") or "",
                "source": "exa",
                "query": search_query,
            })

        logger.info("ExaSearchAdapter returned %d results", len(results))
        return results