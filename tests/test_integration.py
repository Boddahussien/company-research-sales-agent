import sys
import pytest

from langchain_core.messages import AIMessage

import graph.research_subgraph
sg = sys.modules["graph.research_subgraph"]


# =========================================================
# HELPERS
# =========================================================

def make_initial_state():

    return {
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


# =========================================================
# FAKE LLM
# =========================================================

class FakeLLM:

    def __init__(self):

        self.research_calls = 0

        self.evaluation_calls = 0

        self.report_calls = 0

    async def decide_next_action(
        self,
        **kwargs,
    ):

        self.research_calls += 1

        # -------------------------------------------------
        # First research iteration
        # -------------------------------------------------

        if self.research_calls == 1:

            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "search_company",

                        "args": {
                            "company_name": "Microsoft",
                            "company_domain": "microsoft.com",
                            "query": (
                                "Microsoft company overview "
                                "products and services"
                            ),
                        },

                        "id": "call_1",

                        "type": "tool_call",
                    }
                ],
            )

        # -------------------------------------------------
        # Second research iteration
        # -------------------------------------------------

        if self.research_calls == 2:

            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "search_company",

                        "args": {
                            "company_name": "Microsoft",
                            "company_domain": "microsoft.com",
                            "query": (
                                "Microsoft current hiring trends"
                            ),
                        },

                        "id": "call_2",

                        "type": "tool_call",
                    }
                ],
            )

        # -------------------------------------------------
        # No more research
        # -------------------------------------------------

        return AIMessage(
            content="Research is sufficient.",
            tool_calls=[],
        )

    async def evaluate_research(
        self,
        **kwargs,
    ):

        self.evaluation_calls += 1

        # -------------------------------------------------
        # First evaluation
        # -------------------------------------------------

        if self.evaluation_calls == 1:

            return {
                "decision": "RESEARCH_MORE",

                "research_area": "Hiring",

                "missing_information": [
                    "Current hiring signals"
                ],

                "recommended_query": (
                    "Microsoft current hiring trends"
                ),

                "reason": (
                    "Hiring information is missing."
                ),
            }

        # -------------------------------------------------
        # Second evaluation
        # -------------------------------------------------

        return {
            "decision": "SUFFICIENT",

            "research_area": "",

            "missing_information": [],

            "recommended_query": "",

            "reason": (
                "Enough evidence has been collected."
            ),
        }

    async def generate_report(
        self,
        **kwargs,
    ):

        self.report_calls += 1

        assert (
            kwargs["company_name"]
            == "Microsoft"
        )

        assert (
            kwargs["company_domain"]
            == "microsoft.com"
        )

        assert kwargs["content"]

        return "# Microsoft Research Report"

    async def discover_lookalikes(
        self,
        **kwargs,
    ):
        return []


# =========================================================
# FAKE SEARCH TOOL
# =========================================================

class FakeSearchAdapter:

    def __init__(self):

        self.calls = []

    def search(
        self,
        company_name,
        company_domain=None,
        query=None,
    ):

        self.calls.append(
            {
                "company_name": company_name,
                "company_domain": company_domain,
                "query": query,
            }
        )

        return [
            {
                "title": "Microsoft Overview",

                "url": (
                    "https://microsoft.com/about"
                ),

                "snippet": (
                    "Microsoft is a technology company."
                ),

                "source": "fake",
            },

            {
                "title": "Microsoft Careers",

                "url": (
                    "https://careers.microsoft.com"
                ),

                "snippet": (
                    "Microsoft careers and jobs."
                ),

                "source": "fake",
            },
        ]


# =========================================================
# FAKE SCRAPER
# =========================================================

class FakeScraper:

    def __init__(self):

        self.calls = []

    def scrape(
        self,
        urls,
    ):

        self.calls.append(
            list(urls)
        )

        return (
            "Microsoft scraped evidence "
            "about products, services, "
            "business operations, and hiring."
        )


# =========================================================
# INTEGRATION TEST
# =========================================================

@pytest.mark.asyncio
async def test_full_research_graph(
    monkeypatch,
):

    fake_llm = FakeLLM()

    fake_search = FakeSearchAdapter()

    fake_scraper = FakeScraper()

    # -----------------------------------------------------
    # Replace external dependencies
    # -----------------------------------------------------

    monkeypatch.setattr(
        sg,
        "llm_adapter",
        fake_llm,
    )

    monkeypatch.setattr(
        sg,
        "scraper_adapter",
        fake_scraper,
    )

    # -----------------------------------------------------
    # Replace search tool adapter
    # -----------------------------------------------------

    from infrastructure.tools import search_tools

    monkeypatch.setattr(
        search_tools,
        "search_adapter",
        fake_search,
    )

    # -----------------------------------------------------
    # Execute complete LangGraph
    # -----------------------------------------------------

    result = await sg.research_subgraph.ainvoke(
        make_initial_state()
    )

    # =====================================================
    # FINAL STATE
    # =====================================================

    assert result["company_name"] == "Microsoft"

    assert (
        result["company_domain"]
        == "microsoft.com"
    )

    # =====================================================
    # RESEARCH
    # =====================================================

    assert (
        result["iteration"]
        >= 1
    )

    assert (
        len(result["search_results"])
        > 0
    )

    # =====================================================
    # SCRAPING
    # =====================================================

    assert (
        len(result["scraped_urls"])
        > 0
    )

    assert (
        result["scraped_content"]
    )

    # =====================================================
    # EVALUATION
    # =====================================================

    assert (
        result["evaluation"]
    )

    assert (
        result["evaluation"]["decision"]
        == "SUFFICIENT"
    )

    # =====================================================
    # REPORT
    # =====================================================

    assert (
        result["report"]
        == "# Microsoft Research Report"
    )

    # =====================================================
    # BEHAVIOR
    # =====================================================

    assert (
        fake_llm.research_calls
        >= 2
    )

    assert (
        fake_llm.evaluation_calls
        >= 2
    )

    assert (
        fake_llm.report_calls
        == 1
    )

    assert (
        len(fake_search.calls)
        >= 2
    )

    assert (
        len(fake_scraper.calls)
        >= 1
    )