# =========================================================
# graph/state.py
# =========================================================

"""
State definitions for the multi-agent research system.

ResearchState   — per-company deep research state.
CompanyInput    — lightweight company identifier.
OrchestratorState — top-level batch orchestration state.
"""

from typing import Annotated, TypedDict

from langgraph.graph import add_messages


# =========================================================
# PER-COMPANY DEEP RESEARCH STATE
# =========================================================

class ResearchState(TypedDict, total=False):

    company_name: str

    company_domain: str | None

    search_results: list[dict]

    scraped_urls: list[str]

    scraped_content: str

    research_context: str

    report: str

    messages: Annotated[list, add_messages]

    iteration: int

    evaluation: dict

    evaluation_history: list[dict]

    lookalikes: list[dict]


# =========================================================
# LIGHTWEIGHT COMPANY IDENTIFIER
# =========================================================

class CompanyInput(TypedDict, total=False):

    company_name: str

    company_domain: str | None
    
    summary: str | None


# =========================================================
# TOP-LEVEL ORCHESTRATOR STATE
# =========================================================

class OrchestratorState(TypedDict, total=False):

    companies: list[CompanyInput]

    icp_description: str

    filtered_companies: list[CompanyInput]

    results: list[dict]

    cached_results: list[dict]