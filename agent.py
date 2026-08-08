"""Composition root for the Company Research Agent."""

from dotenv import load_dotenv

from infrastructure.serp_search import SerpSearchAdapter
from infrastructure.exa_search import ExaSearchAdapter
from infrastructure.firecrawl_scraper import FirecrawlScraperAdapter
from infrastructure.aurai_llm import AuraiLLMAdapter
from infrastructure.search_aggregator import SearchAggregator

from application.research_service import ResearchService


load_dotenv()


serp_search_adapter = SerpSearchAdapter()
exa_search_adapter = ExaSearchAdapter()

search_adapter = SearchAggregator(
    [
        serp_search_adapter,
        exa_search_adapter,
    ]
)

scraper_adapter = FirecrawlScraperAdapter()
llm_adapter = AuraiLLMAdapter()


# Connect infrastructure to the application layer
research_service = ResearchService(
    search_adapter=search_adapter,
    scraper_adapter=scraper_adapter,
    llm_adapter=llm_adapter,
)


async def research_company(
    company_name: str,
    company_domain: str | None = None,
) -> str:
    """Run the complete company research pipeline."""

    return await research_service.research_company(
        company_name=company_name,
        company_domain=company_domain,
    )