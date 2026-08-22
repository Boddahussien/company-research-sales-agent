import logging

from langchain_core.tools import tool

from infrastructure.container import search_adapter

logger = logging.getLogger(__name__)


@tool
def search_company(
    company_name: str,
    company_domain: str | None = None,
    query: str | None = None,
) -> list[dict]:
    """
    Search the web for external evidence about a company.

    Use this tool when additional evidence is required.

    The query should focus on one specific missing
    research area.
    """

    logger.info(
        "search_company called: company=%s domain=%s query=%s",
        company_name,
        company_domain,
        query,
    )

    results = search_adapter.search(
        company_name=company_name,
        company_domain=company_domain,
        query=query,
    )

    logger.info(
        "search_company returned %d results",
        len(results),
    )

    return results