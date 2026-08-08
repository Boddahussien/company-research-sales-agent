from typing import Protocol


class SearchPort(Protocol):
    def search(self, query: str) -> list[dict]:
        """Search the web and return normalized results."""
        


class ScraperPort(Protocol):
    def scrape(self, urls: list[str], max_pages: int = 5) -> str:
        """Scrape web pages and return readable content."""
        


class LLMPort(Protocol):
    async def generate(
        self,
        company_name: str,
        company_domain: str | None,
        content: str,
    ) -> str:
        """Generate a research report."""
        