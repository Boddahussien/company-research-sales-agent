# =========================================================
# graph/filter_agent.py
# =========================================================

"""
Batch Filter Agent — ICP-based company filtering.

Chunks large company lists into batches of 10 and uses
a lightweight LLM call (no tools) to evaluate each batch
against the Ideal Customer Profile.

7,000 companies ÷ 10 per batch = 700 LLM calls.
"""

import asyncio
import logging
import os

from dotenv import load_dotenv

from infrastructure.container import llm_adapter

from graph.state import (
    CompanyInput,
    OrchestratorState,
)


load_dotenv()

logger = logging.getLogger(__name__)


# =========================================================
# CONFIGURATION
# =========================================================

FILTER_BATCH_SIZE = int(
    os.getenv(
        "FILTER_BATCH_SIZE",
        "10",
    )
)

FILTER_CONCURRENCY = int(
    os.getenv(
        "FILTER_CONCURRENCY",
        "5",
    )
)


# =========================================================
# BATCH PROCESSING
# =========================================================

def _chunk_list(
    items: list,
    chunk_size: int,
) -> list[list]:
    """Split a list into chunks of chunk_size."""

    return [
        items[i : i + chunk_size]
        for i in range(
            0,
            len(items),
            chunk_size,
        )
    ]


async def _filter_single_batch(
    batch: list[CompanyInput],
    icp_description: str,
    semaphore: asyncio.Semaphore,
    batch_index: int,
) -> list[CompanyInput]:
    """
    Filter a single batch of companies through the LLM.

    Uses the semaphore to limit concurrent LLM calls.
    """

    async with semaphore:

        logger.info(
            "Filtering batch %d (%d companies)",
            batch_index,
            len(batch),
        )

        batch_dicts = [
            {
                "company_name": c["company_name"],
                "company_domain": c.get("company_domain"),
                "summary": c.get("summary", ""), # Added summary from lightweight search
            }
            for c in batch
        ]

        try:

            relevant = (
                await llm_adapter.filter_companies_batch(
                    companies=batch_dicts,
                    icp_description=icp_description,
                )
            )

        except Exception:

            logger.exception(
                "Filter batch %d failed. "
                "Keeping all companies in batch.",
                batch_index,
            )

            # On error, keep all companies to avoid
            # false-negative data loss.
            return list(batch)

        # Normalize back to CompanyInput dicts.
        result: list[CompanyInput] = []

        for company in relevant:

            if not isinstance(company, dict):
                continue

            name = company.get(
                "company_name",
                "",
            )

            if not name:
                continue

            result.append(
                CompanyInput(
                    company_name=name,
                    company_domain=company.get("company_domain"),
                    summary=company.get("summary"),
                )
            )

        logger.info(
            "Batch %d: %d/%d companies passed filter",
            batch_index,
            len(result),
            len(batch),
        )

        return result


# =========================================================
# FILTER AGENT NODE
# =========================================================

async def filter_agent_node(
    state: OrchestratorState,
):
    """
    Batch Filter Agent node for the orchestrator graph.

    Chunks companies into batches of FILTER_BATCH_SIZE,
    runs concurrent LLM filtering with FILTER_CONCURRENCY
    parallel calls, and returns filtered_companies.

    If icp_description is empty, this node passes all
    companies through without filtering.
    """

    companies = state.get(
        "companies",
        [],
    )

    icp_description = (
        state.get(
            "icp_description",
            "",
        )
        or ""
    ).strip()

    # -------------------------------------------------
    # No ICP → bypass filter entirely
    # -------------------------------------------------

    if not icp_description:

        logger.info(
            "No ICP description provided. "
            "Bypassing filter agent. "
            "All %d companies proceed to research.",
            len(companies),
        )

        return {
            "filtered_companies": list(
                companies
            ),
        }

    # -------------------------------------------------
    # Chunk and filter
    # -------------------------------------------------

    logger.info(
        "Filtering %d companies against ICP "
        "(batch_size=%d, concurrency=%d)",
        len(companies),
        FILTER_BATCH_SIZE,
        FILTER_CONCURRENCY,
    )

    batches = _chunk_list(
        companies,
        FILTER_BATCH_SIZE,
    )

    semaphore = asyncio.Semaphore(
        FILTER_CONCURRENCY
    )

    tasks = [
        _filter_single_batch(
            batch=batch,
            icp_description=icp_description,
            semaphore=semaphore,
            batch_index=i,
        )
        for i, batch in enumerate(batches)
    ]

    batch_results = await asyncio.gather(
        *tasks
    )

    filtered: list[CompanyInput] = []

    for batch_result in batch_results:
        filtered.extend(batch_result)

    logger.info(
        "Filter complete: %d/%d companies passed",
        len(filtered),
        len(companies),
    )

    return {
        "filtered_companies": filtered,
    }