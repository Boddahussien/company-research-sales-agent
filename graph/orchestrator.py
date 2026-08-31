# =========================================================
# graph/orchestrator.py
# =========================================================

"""
Main Orchestrator Graph — Enterprise Multi-Agent System.

Coordinates the full pipeline:

    cache_check → filter_agent → fan_out (Send API)
        → [deep_research sub-graph × N concurrent]
        → reduce → END

Uses LangGraph's Send() API for concurrent map-reduce
execution of deep research across filtered companies.
"""

import logging

from langgraph.constants import Send
from langgraph.graph import (
    StateGraph,
    START,
    END,
)

from infrastructure.cache import research_cache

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
    """
    Check the cache for each company in the input list.

    Companies with cached reports are moved to
    cached_results and removed from the companies
    list to avoid redundant research.
    """

    companies = state.get(
        "companies",
        [],
    )

    cached_results: list[dict] = []
    remaining: list[CompanyInput] = []

    for company in companies:

        name = company["company_name"]

        domain = company.get(
            "company_domain"
        )

        entry = research_cache.get(
            company_name=name,
            company_domain=domain,
        )

        if entry is not None:

            logger.info(
                "Cache hit for %s — skipping research",
                name,
            )

            cached_results.append(
                {
                    "company_name": name,
                    "company_domain": domain,
                    "report": entry.report,
                    "lookalikes": entry.lookalikes,
                    "from_cache": True,
                }
            )

        else:

            remaining.append(company)

    logger.info(
        "Cache check: %d hits, %d misses",
        len(cached_results),
        len(remaining),
    )

    return {
        "companies": remaining,
        "cached_results": cached_results,
    }


# =========================================================
# FAN-OUT NODE (SEND API)
# =========================================================

def fan_out_node(
    state: OrchestratorState,
):
    """
    Fan-out: use LangGraph Send() to launch concurrent
    deep research sub-graph executions.

    Each Send targets the 'deep_research' node with
    a per-company ResearchState.
    """

    companies = state.get(
        "filtered_companies",
        [],
    )

    if not companies:

        logger.info(
            "No companies to research after filtering"
        )

        return []

    logger.info(
        "Fanning out %d companies for deep research",
        len(companies),
    )

    sends = []

    for company in companies:

        sends.append(
            Send(
                "deep_research",
                {
                    "company_name": company[
                        "company_name"
                    ],
                    "company_domain": company.get(
                        "company_domain"
                    ),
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
    """
    Wrapper that runs the deep research sub-graph
    for a single company.

    This is the target of each Send() call.

    Returns the result dict for aggregation.
    """

    company_name = state["company_name"]

    company_domain = state.get(
        "company_domain"
    )

    logger.info(
        "Starting deep research for %s",
        company_name,
    )

    result = await research_subgraph.ainvoke(
        {
            "company_name": company_name,
            "company_domain": company_domain,
        }
    )

    report = result.get(
        "report",
        "",
    )

    lookalikes = result.get(
        "lookalikes",
        [],
    )

    logger.info(
        "Deep research completed for %s "
        "(%d chars, %d lookalikes)",
        company_name,
        len(report),
        len(lookalikes),
    )

    return {
        "results": [
            {
                "company_name": company_name,
                "company_domain": company_domain,
                "report": report,
                "lookalikes": lookalikes,
                "from_cache": False,
            }
        ],
    }


# =========================================================
# REDUCE NODE
# =========================================================

def reduce_node(
    state: OrchestratorState,
):
    """
    Merge results from concurrent deep research runs
    with cached results into the final results list.
    """

    results = list(
        state.get(
            "results",
            [],
        )
    )

    cached = state.get(
        "cached_results",
        [],
    )

    all_results = cached + results

    logger.info(
        "Reduce: %d cached + %d researched = %d total",
        len(cached),
        len(results),
        len(all_results),
    )

    return {
        "results": all_results,
    }


# =========================================================
# ROUTE AFTER FILTER
# =========================================================

def route_after_filter(
    state: OrchestratorState,
):
    """
    After the filter agent, decide whether to fan out
    for deep research or skip to reduce.
    """

    filtered = state.get(
        "filtered_companies",
        [],
    )

    if not filtered:

        logger.info(
            "No companies after filtering. "
            "Skipping to reduce."
        )

        return "reduce"

    return "fan_out"


# =========================================================
# BUILD ORCHESTRATOR GRAPH
# =========================================================

def build_orchestrator_graph():
    """
    Build and compile the main orchestrator graph.

    Flow:
        START → cache_check → filter_agent
            → fan_out (Send API) → deep_research × N
            → reduce → END

    The results reducer uses the OrchestratorState's
    `results` list as an append-only accumulator.
    """

    # Use a custom reducer for results to support
    # append semantics from concurrent Send nodes.

    from typing import Annotated

    def _results_reducer(
        existing: list[dict],
        new: list[dict],
    ) -> list[dict]:
        """Append new results to existing results."""
        if existing is None:
            existing = []
        if new is None:
            new = []
        return existing + new

    class OrchestratorGraphState(OrchestratorState):
        results: Annotated[
            list[dict],
            _results_reducer,
        ]

    builder = StateGraph(
        OrchestratorGraphState
    )

    # -------------------------------------------------
    # NODES
    # -------------------------------------------------

    builder.add_node(
        "cache_check",
        cache_check_node,
    )

    builder.add_node(
        "filter_agent",
        filter_agent_node,
    )

    builder.add_node(
        "deep_research",
        deep_research_node,
    )

    builder.add_node(
        "reduce",
        reduce_node,
    )

    # -------------------------------------------------
    # EDGES
    # -------------------------------------------------

    builder.add_edge(
        START,
        "cache_check",
    )

    builder.add_edge(
        "cache_check",
        "filter_agent",
    )

    builder.add_conditional_edges(
        "filter_agent",
        fan_out_node,
        ["deep_research", "reduce"],
    )

    builder.add_edge(
        "deep_research",
        "reduce",
    )

    builder.add_edge(
        "reduce",
        END,
    )

    return builder.compile()


# =========================================================
# COMPILED ORCHESTRATOR GRAPH
# =========================================================

orchestrator_graph = build_orchestrator_graph()
