import json
import sys
import pytest

from langchain_core.messages import (
    AIMessage,
    ToolMessage,
)

import graph.research_subgraph
sg = sys.modules["graph.research_subgraph"]


# =========================================================
# HELPERS
# =========================================================

def make_state(**overrides):
    state = {
        "company_name": "Microsoft",
        "company_domain": "microsoft.com",
        "search_results": [],
        "scraped_urls": [],
        "scraped_content": "",
        "research_context": "",
        "report": "",
        "messages": [],
        "iteration": 0,
        "evaluation": {},
        "evaluation_history": [],
    }

    state.update(overrides)

    return state


# =========================================================
# TEST 1
# build_research_context
# =========================================================

def test_build_research_context():

    results = [
        {
            "title": "Microsoft",
            "url": "https://microsoft.com",
            "snippet": "Technology company",
            "source": "serpapi",
        }
    ]

    context = sg.build_research_context(
        search_results=results,
        scraped_content="Microsoft scraped content",
    )

    assert "Microsoft" in context
    assert "Technology company" in context
    assert "Microsoft scraped content" in context


# =========================================================
# TEST 2
# Researcher increments iteration
# =========================================================

@pytest.mark.asyncio
async def test_researcher_increments_iteration(
    monkeypatch,
):

    class FakeLLM:

        async def decide_next_action(
            self,
            **kwargs,
        ):

            return AIMessage(
                content="",
                tool_calls=[],
            )

    monkeypatch.setattr(
        sg,
        "llm_adapter",
        FakeLLM(),
    )

    state = make_state(
        iteration=1,
    )

    result = await sg.researcher_node(
        state
    )

    assert result["iteration"] == 2


# =========================================================
# TEST 3
# Maximum research iteration -> report
# =========================================================

def test_router_at_maximum_iteration_returns_report():

    message = AIMessage(
        content="",
        tool_calls=[
            {
                "name": "search_company",
                "args": {
                    "company_name": "Microsoft",
                    "company_domain": "microsoft.com",
                    "query": "Microsoft expansion",
                },
                "id": "call_123",
                "type": "tool_call",
            }
        ],
    )

    state = make_state(
        iteration=3,
        messages=[
            message
        ],
    )

    route = sg.route_after_researcher(
        state
    )

    assert route == "report"


# =========================================================
# TEST 4
# Researcher without tool call -> report
# =========================================================

def test_router_without_tool_call_returns_report():

    message = AIMessage(
        content="Research is sufficient.",
        tool_calls=[],
    )

    state = make_state(
        iteration=1,
        messages=[
            message
        ],
    )

    route = sg.route_after_researcher(
        state
    )

    assert route == "report"


# =========================================================
# TEST 5
# Evaluator requests more research
# =========================================================

def test_evaluator_routes_to_researcher():

    state = make_state(
        iteration=1,
        evaluation={
            "decision": "RESEARCH_MORE",
            "research_area": "Hiring",
            "missing_information": [
                "Current hiring signals"
            ],
            "recommended_query": (
                "Microsoft current hiring trends 2025"
            ),
            "reason": "Hiring information is missing.",
        },
    )

    route = sg.route_after_evaluator(
        state
    )

    assert route == "researcher"


# =========================================================
# TEST 6
# Evaluator sufficient -> report
# =========================================================

def test_evaluator_sufficient_routes_to_report():

    state = make_state(
        iteration=1,
        evaluation={
            "decision": "SUFFICIENT",
            "research_area": "",
            "missing_information": [],
            "recommended_query": "",
            "reason": "Enough evidence collected.",
        },
    )

    route = sg.route_after_evaluator(
        state
    )

    assert route == "report"


# =========================================================
# TEST 7
# Evaluator requests more research but no query
# =========================================================

def test_evaluator_missing_query_routes_to_report():

    state = make_state(
        iteration=1,
        evaluation={
            "decision": "RESEARCH_MORE",
            "research_area": "Hiring",
            "missing_information": [
                "Hiring information"
            ],
            "recommended_query": "",
            "reason": "More evidence needed.",
        },
    )

    route = sg.route_after_evaluator(
        state
    )

    assert route == "report"


# =========================================================
# TEST 8
# Maximum iterations after evaluator -> report
# =========================================================

def test_max_iterations_after_evaluator_routes_to_report():

    state = make_state(
        iteration=3,
        evaluation={
            "decision": "RESEARCH_MORE",
            "research_area": "Expansion",
            "missing_information": [
                "Expansion targets"
            ],
            "recommended_query": (
                "Microsoft 2025 expansion targets"
            ),
            "reason": "Expansion information is missing.",
        },
    )

    route = sg.route_after_evaluator(
        state
    )

    assert route == "report"


# =========================================================
# TEST 9
# Tool results are deduplicated
# =========================================================

def test_collect_tool_results_deduplicates_urls():

    tool_result = [
        {
            "title": "Microsoft",
            "url": "https://microsoft.com/about",
            "snippet": "About Microsoft",
            "source": "serpapi",
        },
        {
            "title": "Microsoft Careers",
            "url": "https://careers.microsoft.com",
            "snippet": "Careers",
            "source": "exa",
        },
    ]

    tool_message = ToolMessage(
        content=json.dumps(
            tool_result
        ),
        name="search_company",
        tool_call_id="call_123",
    )

    state = make_state(
        search_results=[
            {
                "title": "Existing",
                "url": "https://microsoft.com/about",
                "snippet": "Existing result",
                "source": "serpapi",
            }
        ],
        messages=[
            tool_message
        ],
    )

    result = sg.collect_tool_results(
        state
    )

    urls = [
        item["url"]
        for item in result["search_results"]
    ]

    assert urls.count(
        "https://microsoft.com/about"
    ) == 1

    assert (
        "https://careers.microsoft.com"
        in urls
    )


# =========================================================
# TEST 10
# Scraper skips already scraped URLs
# =========================================================

def test_scrape_node_skips_existing_urls(
    monkeypatch,
):

    scraped = []

    class FakeScraper:

        def scrape(
            self,
            urls,
        ):

            scraped.extend(
                urls
            )

            return "NEW CONTENT"

    monkeypatch.setattr(
        sg,
        "scraper_adapter",
        FakeScraper(),
    )

    state = make_state(
        search_results=[
            {
                "title": "Already scraped",
                "url": "https://microsoft.com/about",
                "snippet": "",
                "source": "serpapi",
            },
            {
                "title": "New page",
                "url": "https://microsoft.com/news",
                "snippet": "",
                "source": "serpapi",
            },
        ],
        scraped_urls=[
            "https://microsoft.com/about"
        ],
    )

    result = sg.scrape_node(
        state
    )

    assert (
        "https://microsoft.com/about"
        not in scraped
    )

    assert (
        "https://microsoft.com/news"
        in scraped
    )

    assert (
        "https://microsoft.com/news"
        in result["scraped_urls"]
    )


# =========================================================
# TEST 11
# Scraper limits URLs per iteration
# =========================================================

def test_scrape_node_limits_urls(
    monkeypatch,
):

    scraped = []

    class FakeScraper:

        def scrape(
            self,
            urls,
        ):

            scraped.extend(
                urls
            )

            return "CONTENT"

    monkeypatch.setattr(
        sg,
        "scraper_adapter",
        FakeScraper(),
    )

    results = []

    for index in range(10):

        results.append(
            {
                "title": f"Page {index}",
                "url": f"https://example.com/{index}",
                "snippet": "",
                "source": "serpapi",
            }
        )

    state = make_state(
        search_results=results
    )

    sg.scrape_node(
        state
    )

    assert len(scraped) == 3


# =========================================================
# TEST 12
# Normalization preserves company identity
# =========================================================

def test_normalize_tool_call_preserves_company_identity():

    response = AIMessage(
        content="",
        tool_calls=[
            {
                "name": "search_company",
                "args": {
                    "company_name": "Wrong Company",
                    "company_domain": None,
                    "query": "something",
                },
                "id": "call_123",
                "type": "tool_call",
            }
        ],
    )

    state = make_state(
        company_name="Microsoft",
        company_domain="microsoft.com",
    )

    normalized = sg.normalize_research_tool_calls(
        response=response,
        state=state,
    )

    call = normalized.tool_calls[0]

    assert (
        call["args"]["company_name"]
        == "Microsoft"
    )

    assert (
        call["args"]["company_domain"]
        == "microsoft.com"
    )


# =========================================================
# TEST 13
# Evaluator query has priority
# =========================================================

def test_evaluator_query_has_priority():

    response = AIMessage(
        content="",
        tool_calls=[
            {
                "name": "search_company",
                "args": {
                    "company_name": "Microsoft",
                    "company_domain": "microsoft.com",
                    "query": "random LLM query",
                },
                "id": "call_123",
                "type": "tool_call",
            }
        ],
    )

    state = make_state(
        evaluation={
            "decision": "RESEARCH_MORE",
            "research_area": "Hiring",
            "missing_information": [
                "Hiring signals"
            ],
            "recommended_query": (
                "Microsoft current hiring trends 2025"
            ),
            "reason": "Need hiring evidence.",
        }
    )

    normalized = sg.normalize_research_tool_calls(
        response=response,
        state=state,
    )

    call = normalized.tool_calls[0]

    assert (
        call["args"]["query"]
        == "Microsoft current hiring trends 2025"
    )


# =========================================================
# TEST 14
# Report node calls final report generator
# =========================================================

@pytest.mark.asyncio
async def test_report_node(
    monkeypatch,
):

    class FakeLLM:

        async def generate_report(
            self,
            **kwargs,
        ):

            assert (
                kwargs["company_name"]
                == "Microsoft"
            )

            assert (
                kwargs["company_domain"]
                == "microsoft.com"
            )

            assert (
                "Microsoft evidence"
                in kwargs["content"]
            )

            return "# Microsoft Report"

    monkeypatch.setattr(
        sg,
        "llm_adapter",
        FakeLLM(),
    )

    state = make_state(
        research_context="Microsoft evidence"
    )

    result = await sg.report_node(
        state
    )

    assert (
        result["report"]
        == "# Microsoft Report"
    )


# =========================================================
# TEST 15
# Final iteration after evaluator -> report
# =========================================================

def test_final_iteration_always_goes_to_report():

    state = make_state(
        iteration=3,
        evaluation={
            "decision": "RESEARCH_MORE",
            "missing_information": [
                "Expansion targets"
            ],
            "research_area": "Business expansion",
            "recommended_query": (
                "Microsoft 2025 strategic expansion targets"
            ),
            "reason": "More evidence was requested.",
        },
    )

    assert (
        sg.route_after_evaluator(state)
        == "report"
    )