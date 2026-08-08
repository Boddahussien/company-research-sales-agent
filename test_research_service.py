import asyncio

from application.research_service import ResearchService
from infrastructure.search_aggregator import SearchAggregator
from infrastructure.serp_search import SerpSearchAdapter
from infrastructure.exa_search import ExaSearchAdapter
from infrastructure.firecrawl_scraper import FirecrawlScraperAdapter
from infrastructure.aurai_llm import AuraiLLMAdapter


async def main():

    search_adapter = SearchAggregator([
        SerpSearchAdapter(),
        ExaSearchAdapter(),
    ])

    scraper_adapter = FirecrawlScraperAdapter()
    llm_adapter = AuraiLLMAdapter()

    service = ResearchService(
        search_adapter=search_adapter,
        scraper_adapter=scraper_adapter,
        llm_adapter=llm_adapter,
    )

    result = await service.research_company(
        company_name="Microsoft",
        company_domain="microsoft.com",
    )

    print("\n========== FINAL REPORT ==========\n")
    print(result)


if __name__ == "__main__":
    asyncio.run(main())