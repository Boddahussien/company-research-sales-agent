# =========================================================
# graph/orchestrator.py
# =========================================================

"""
Main Orchestrator Graph — Enterprise Multi-Agent System.

Coordinates the full pipeline:

    cache_check → lightweight_search → filter_agent → fan_out (Send API)
        → [deep_research sub-graph × N concurrent]
        → reduce → END

Uses LangGraph's Send() API for concurrent map-reduce
execution of deep research across filtered companies.
"""

import logging
import asyncio

from langgraph.types import Send
from langgraph.graph import (
    StateGraph,
    START,
    END,
)

from infrastructure.cache import research_cache
from infrastructure.container import search_adapter

from graph.state import (
    CompanyInput,
    ResearchState,
    OrchestratorState,
)

from graph.filter_agent import filter_agent_node
from graph.research_subgraph import research_subgraph


logger = logging.getLogger(__name__)


# =========================================================
# CACHE CHECK NODE
# =========================================================

def cache_check_node(
    state: OrchestratorState,
):
    companies = state.get("companies", [])
    cached_results: list[dict] = []
    remaining: list[CompanyInput] = []

    for company in companies:
        name = company["company_name"]
        domain = company.get("company_domain")
        entry = research_cache.get(company_name=name, company_domain=domain)

        if entry is not None:
            logger.info("Cache hit for %s — skipping research", name)
            cached_results.append({
                "company_name": name,
                "company_domain": domain,
                "report": entry.report,
                "lookalikes": entry.lookalikes,
                "from_cache": True,
            })
        else:
            remaining.append(company)

    logger.info("Cache check: %d hits, %d misses", len(cached_results), len(remaining))

    return {
        "companies": remaining,
        "cached_results": cached_results,
    }


# =========================================================
# LIGHTWEIGHT SEARCH NODE
# =========================================================

async def lightweight_search_node(
    state: OrchestratorState,
):
    """
    Performs a very fast, single-query search to get a brief
    summary of the company before it goes to the ICP Filter.
    Saves API credits and deep-research time.
    """
    companies = state.get("companies", [])
    
    if not companies:
        return {"companies": []}
        
    logger.info("Performing lightweight search for %d companies", len(companies))

    def _quick_search(comp):
        try:
            name = comp["company_name"]
            domain = comp.get("company_domain")
            res = search_adapter.search(
                company_name=name,
                company_domain=domain,
                query="overview summary what they do"
            )
            # Take snippets from top 2 results to form a quick summary
            snippets = [r.get("snippet", "") for r in res[:2]]
            return " | ".join(snippets)
        except Exception as e:
            logger.warning("Lightweight search failed for %s: %s", comp["company_name"], str(e))
            return ""

    loop = asyncio.get_running_loop()
    # Run the blocking search calls concurrently in thread pool
    tasks = [loop.run_in_executor(None, _quick_search, c) for c in companies]
    summaries = await asyncio.gather(*tasks)

    for comp, summary in zip(companies, summaries):
        comp["summary"] = summary

    return {"companies": companies}


# =========================================================
# FAN-OUT NODE (SEND API)
# =========================================================

def fan_out_node(
    state: OrchestratorState,
):
    filtered = state.get("filtered_companies", [])
    cached = state.get("cached_results", [])

    if not filtered:
        logger.info("No companies to research after filtering")
        # Route to END explicitly if absolutely nothing to do
        if not cached:
            return END
        else:
            return "reduce"

    logger.info("Fanning out %d companies for deep research", len(filtered))

    sends = []
    for company in filtered:
        sends.append(
            Send(
                "deep_research",
                {
                    "company_name": company["company_name"],
                    "company_domain": company.get("company_domain"),
                },
            )
        )

    return sends


# =========================================================
# DEEP RESEARCH WRAPPER NODE
# =========================================================

async def deep_research_node(
    state: ResearchState,
):
    company_name = state["company_name"]
    company_domain = state.get("company_domain")

    logger.info("Starting deep research for %s", company_name)

    result = await research_subgraph.ainvoke(
        {
            "company_name": company_name,
            "company_domain": company_domain,
        }
    )

    report = result.get("report", "")
    lookalikes = result.get("lookalikes", [])

    logger.info(
        "Deep research completed for %s (%d chars, %d lookalikes)",
        company_name, len(report), len(lookalikes),
    )

    return {
        "results": [{
            "company_name": company_name,
            "company_domain": company_domain,
            "report": report,
            "lookalikes": lookalikes,
            "from_cache": False,
        }],
    }


# =========================================================
# REDUCE NODE
# =========================================================

def reduce_node(
    state: OrchestratorState,
):
    results = list(state.get("results", []))
    cached = state.get("cached_results", [])
    all_results = cached + results

    logger.info("Reduce: %d cached + %d researched = %d total", len(cached), len(results), len(all_results))

    return {
        "results": all_results,
    }


# =========================================================
# BUILD ORCHESTRATOR GRAPH
# =========================================================

def build_orchestrator_graph():
    from typing import Annotated

    def _results_reducer(existing: list[dict], new: list[dict]) -> list[dict]:
        if existing is None: existing = []
        if new is None: new = []
        return existing + new

    class OrchestratorGraphState(OrchestratorState):
        results: Annotated[list[dict], _results_reducer]

    builder = StateGraph(OrchestratorGraphState)

    builder.add_node("cache_check", cache_check_node)
    builder.add_node("lightweight_search", lightweight_search_node)
    builder.add_node("filter_agent", filter_agent_node)
    builder.add_node("deep_research", deep_research_node)
    builder.add_node("reduce", reduce_node)

    # -------------------------------------------------
    # EDGES
    # -------------------------------------------------
    builder.add_edge(START, "cache_check")
    builder.add_edge("cache_check", "lightweight_search")
    builder.add_edge("lightweight_search", "filter_agent")

    builder.add_conditional_edges(
        "filter_agent",
        fan_out_node,
        ["deep_research", "reduce", END],
    )

    builder.add_edge("deep_research", "reduce")
    builder.add_edge("reduce", END)

    return builder.compile()


# =========================================================
# COMPILED ORCHESTRATOR GRAPH
# =========================================================

orchestrator_graph = build_orchestrator_graph()