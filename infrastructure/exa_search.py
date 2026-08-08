from config import EXA_API_KEY

from exa_py import Exa

from domain.ports import SearchPort


class ExaSearchAdapter(SearchPort):
    """Search adapter using Exa."""

    def __init__(self):
        self.client = Exa(
            api_key=EXA_API_KEY
        )

    def search(
        self,
        company_name: str,
        company_domain: str | None = None,
    ) -> list[dict]:

        query = company_name

        if company_domain:
            query = f"{company_name} {company_domain}"

        result = self.client.search_and_contents(
            query=query,
            num_results=5,
            text=True,
        )

        results = []

        for item in result.results:
            results.append(
                {
                    "title": item.title or "",
                    "url": item.url or "",
                    "snippet": getattr(item, "text", "") or "",
                }
            )

        return results