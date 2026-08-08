import logging

from domain.ports import SearchPort, ScraperPort, LLMPort

logger = logging.getLogger(__name__)


class ResearchService:
    """Application service for company research."""

    def __init__(
        self,
        search_adapter: SearchPort,
        scraper_adapter: ScraperPort,
        llm_adapter: LLMPort,
    ):
        self.search_adapter = search_adapter
        self.scraper_adapter = scraper_adapter
        self.llm_adapter = llm_adapter

    async def research_company(
        self,
        company_name: str,
        company_domain: str | None = None,
    ) -> str:

        logger.info(
            "Starting research for company='%s', domain='%s'",
            company_name,
            company_domain,
        )

        # 1. Search
        search_results = self.search_adapter.search(
            company_name,
            company_domain,
        )

        logger.info(
            "Search completed: %d results",
            len(search_results),
        )

        # 2. Extract URLs
        MAX_URLS_TO_SCRAPE = 3

        urls = [
            result["url"]
            for result in search_results
            if result.get("url")
        ][:MAX_URLS_TO_SCRAPE]

        logger.info(
            "URLs extracted: %d",
            len(urls),
        )

        # 3. Scrape
        scraped_content = self.scraper_adapter.scrape(urls)

        logger.info(
            "Scraping completed: %d characters",
            len(scraped_content),
        )

        # 4. Limit content
        scraped_content = scraped_content[:12000]

        logger.info(
            "Content limited to %d characters",
            len(scraped_content),
        )

        # 5. Generate report
        report = await self.llm_adapter.generate_report(
            company_name,
            company_domain,
            scraped_content,
        )

        logger.info("LLM report generated successfully")

        return report