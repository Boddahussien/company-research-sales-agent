"""Infrastructure dependency container."""

from dotenv import load_dotenv

from infrastructure.serp_search import SerpSearchAdapter
from infrastructure.exa_search import ExaSearchAdapter
from infrastructure.firecrawl_scraper import FirecrawlScraperAdapter
from infrastructure.aurai_llm import AuraiLLMAdapter
from infrastructure.search_aggregator import SearchAggregator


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