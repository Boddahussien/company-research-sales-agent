from typing import TypedDict
import logging

from langgraph.graph import StateGraph, START, END

from agent import search_adapter, scraper_adapter, llm_adapter


logger = logging.getLogger(__name__)


class ResearchState(TypedDict):
    company_name: str
    company_domain: str | None

    search_results: list[dict]
    scraped_content: str
    report: str


def search_node(state: ResearchState):
    try:
        results = search_adapter.search(
            state["company_name"],
            state.get("company_domain"),
        )

        logger.info(
            "Search node completed: %d results",
            len(results),
        )

        return {
            "search_results": results
        }

    except Exception:
        logger.exception("Search node failed")
        return {
            "search_results": []
        }


def scrape_node(state: ResearchState):
    urls = [
        result["url"]
        for result in state["search_results"]
        if result.get("url")
    ][:3]

    logger.info("Scraping %d URLs", len(urls))

    try:
        content = scraper_adapter.scrape(urls)

        logger.info(
            "Scrape node completed: %d characters",
            len(content),
        )

        return {
            "scraped_content": content[:12000]
        }

    except Exception:
        logger.exception("Scrape node failed")
        return {
            "scraped_content": ""
        }


async def report_node(state: ResearchState):
    if not state["scraped_content"]:
        return {
            "report": "No website content could be collected."
        }

    try:
        report = await llm_adapter.generate_report(
            state["company_name"],
            state.get("company_domain"),
            state["scraped_content"],
        )

        logger.info("Report node completed")

        return {
            "report": report
        }

    except Exception:
        logger.exception("Report node failed")
        return {
            "report": "Research report generation failed."
        }


graph_builder = StateGraph(ResearchState)

graph_builder.add_node("search", search_node)
graph_builder.add_node("scrape", scrape_node)
graph_builder.add_node("report", report_node)

graph_builder.add_edge(START, "search")
graph_builder.add_edge("search", "scrape")
graph_builder.add_edge("scrape", "report")
graph_builder.add_edge("report", END)

research_graph = graph_builder.compile()