import logging

from config import FIRECRAWL_API_KEY
from firecrawl.v2.client import FirecrawlClient

from domain.ports import ScraperPort


logger = logging.getLogger(__name__)


class FirecrawlScraperAdapter(ScraperPort):
    """Scraper adapter using Firecrawl."""

    def __init__(self):
        self.client = FirecrawlClient(
            api_key=FIRECRAWL_API_KEY
        )

    def scrape(self, urls: list[str]) -> str:
        pages = []

        for url in urls:
            try:
                logger.info("Scraping URL: %s", url)

                result = self.client.scrape(
                    url,
                    formats=["markdown"],
                )

                if result and result.markdown:
                    pages.append(
                        f"--- Content from {url} ---\n"
                        f"{result.markdown}"
                    )

            except Exception as e:
                logger.warning(
                    "Firecrawl failed for %s: %s",
                    url,
                    e,
                )

        return "\n\n".join(pages)