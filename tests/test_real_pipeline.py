import os

import pytest

from graph.research_subgraph import research_subgraph


# =========================================================
# REAL END-TO-END PIPELINE TEST
# =========================================================

@pytest.mark.asyncio
@pytest.mark.integration
async def test_real_company_research():

    # -----------------------------------------------------
    # Required environment variables
    # -----------------------------------------------------

    required_keys = [
        "SERPAPI_API_KEY",
        "EXA_API_KEY",
        "FIRECRAWL_API_KEY",
    ]

    missing_keys = [
        key
        for key in required_keys
        if not os.getenv(key)
    ]

    if missing_keys:

        pytest.skip(
            "Missing required API keys: "
            + ", ".join(missing_keys)
        )

    # -----------------------------------------------------
    # Input company
    # -----------------------------------------------------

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

    # -----------------------------------------------------
    # Run complete LangGraph
    # -----------------------------------------------------

    result = await research_subgraph.ainvoke(
        state
    )

    # -----------------------------------------------------
    # Basic validation
    # -----------------------------------------------------

    assert result is not None

    assert isinstance(
        result,
        dict,
    )

    # -----------------------------------------------------
    # Search results
    # -----------------------------------------------------

    search_results = result.get(
        "search_results",
        [],
    )

    assert isinstance(
        search_results,
        list,
    )

    assert len(
        search_results
    ) > 0

    # -----------------------------------------------------
    # Research context
    # -----------------------------------------------------

    research_context = result.get(
        "research_context",
        "",
    )

    assert isinstance(
        research_context,
        str,
    )

    assert len(
        research_context
    ) > 0

    # -----------------------------------------------------
    # Final report
    # -----------------------------------------------------

    report = result.get(
        "report",
        "",
    )

    assert isinstance(
        report,
        str,
    )

    assert len(
        report.strip()
    ) > 0

    # -----------------------------------------------------
    # Report should contain company name
    # -----------------------------------------------------

    assert (
        "Microsoft"
        in report
    )

    # -----------------------------------------------------
    # Print useful debugging information
    # -----------------------------------------------------

    print(
        "\n"
        + "=" * 70
    )

    print(
        "REAL PIPELINE TEST"
    )

    print(
        "=" * 70
    )

    print(
        f"Search results: "
        f"{len(search_results)}"
    )

    print(
        f"Scraped URLs: "
        f"{len(result.get('scraped_urls', []))}"
    )

    print(
        f"Research context: "
        f"{len(research_context)} chars"
    )

    print(
        f"Iterations: "
        f"{result.get('iteration')}"
    )

    print(
        f"Report length: "
        f"{len(report)} chars"
    )

    print(
        "=" * 70
    )

    print(
        "\nFINAL REPORT\n"
    )

    print(
        report
    )

    print(
        "\n"
        + "=" * 70
    )