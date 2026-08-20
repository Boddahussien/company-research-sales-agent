# =========================================================
# domain/ports.py
# =========================================================

from typing import Protocol, TypedDict


class ResearchEvaluation(TypedDict):
    decision: str
    missing_information: list[str]
    research_area: str
    recommended_query: str
    reason: str


class SearchPort(Protocol):

    def search(
        self,
        company_name: str,
        company_domain: str | None = None,
        query: str | None = None,
    ) -> list[dict]:
        """Search the web and return normalized results."""


class ScraperPort(Protocol):

    def scrape(
        self,
        urls: list[str],
        max_pages: int = 5,
    ) -> str:
        """Scrape web pages and return readable content."""


class LLMPort(Protocol):

    async def decide_next_action(
        self,
        company_name: str,
        company_domain: str | None,
        research_context: str,
        messages: list | None = None,
    ):
        """Decide whether to call a research tool."""

    async def evaluate_research(
        self,
        company_name: str,
        company_domain: str | None,
        research_context: str,
        evaluation_history: list[dict] | None = None,
    ) -> ResearchEvaluation:
        """
        Evaluate research completeness and determine
        whether additional research is required.
        """

    async def generate_report(
        self,
        company_name: str,
        company_domain: str | None,
        content: str,
    ) -> str:
        """Generate a research report."""