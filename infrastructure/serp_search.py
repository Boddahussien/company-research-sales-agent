import logging

from config import SERPAPI_API_KEY
from serpapi import GoogleSearch

from domain.ports import SearchPort


logger = logging.getLogger(__name__)


class SerpSearchAdapter(SearchPort):
    """
    Search adapter using SerpAPI.

    The search depth and fallback queries are set to MINIMUM
    to save API credits and avoid burning queries unnecessarily.
    """

    def search(
        self,
        company_name: str,
        company_domain: str | None = None,
        query: str | None = None,
    ) -> list[dict]:

        queries = []

        if query:
            queries.append(f"{company_name} {query}")
        
        if company_domain and not query:
            # فقط لو مفيش كويري محدد، هندور في الدومين كـ Fallback صغير
            queries.append(f"site:{company_domain}")

        # -------------------------------------------------
        # MINIMAL FALLBACK QUERY
        # -------------------------------------------------
        if not query:
            # استبدلنا 4 عمليات بحث مكلفة بعملية واحدة بس
            queries.append(f"{company_name} company overview")

        results = []
        seen_urls = set()

        for search_query in queries:
            logger.info("SerpAPI query: %s", search_query)

            try:
                # خلينا num=3 (Minimum Search Depth) عشان منسحبش نتايج ملهاش لزمة
                search = GoogleSearch({
                    "q": search_query,
                    "api_key": SERPAPI_API_KEY,
                    "num": 3,
                })
                data = search.get_dict()

            except Exception:
                logger.exception("SerpAPI search failed for query: %s", search_query)
                continue

            for item in data.get("organic_results", []):
                url = item.get("link", "")
                if not url or url in seen_urls:
                    continue

                seen_urls.add(url)
                results.append({
                    "title": item.get("title", ""),
                    "url": url,
                    "snippet": item.get("snippet", ""),
                    "source": "serpapi",
                    "query": search_query,
                })

        logger.info("SerpSearchAdapter returned %d results", len(results))
        return results