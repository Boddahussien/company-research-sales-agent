from config import SERPAPI_API_KEY

from serpapi import GoogleSearch

from domain.ports import SearchPort


class SerpSearchAdapter(SearchPort):
    """Search adapter using SerpAPI."""

    def search(
        self,
        company_name: str,
        company_domain: str | None = None,
    ) -> list[dict]:
        queries = []

        if company_domain:
            queries.append(f"site:{company_domain}")
            queries.append(f"site:{company_domain} about")
            queries.append(f"site:{company_domain} careers")

        queries.append(f"{company_name} latest news")
        queries.append(f"{company_name} funding")

        results = []
        seen_urls = set()

        for query in queries:
            search = GoogleSearch(
                {
                    "q": query,
                    "api_key": SERPAPI_API_KEY,
                    "num": 5,
                }
            )

            data = search.get_dict()

            for item in data.get("organic_results", []):
                url = item.get("link", "")

                if not url or url in seen_urls:
                    continue

                seen_urls.add(url)

                results.append(
                    {
                        "title": item.get("title", ""),
                        "url": url,
                        "snippet": item.get("snippet", ""),
                    }
                )

                if len(results) >= 5:
                    return results

        return results