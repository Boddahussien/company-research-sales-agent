# =========================================================
# graph/filter_agent.py
# =========================================================

import asyncio
import logging
import os
from dotenv import load_dotenv
from infrastructure.container import llm_adapter
from graph.state import CompanyInput, OrchestratorState

load_dotenv()
logger = logging.getLogger(__name__)

FILTER_BATCH_SIZE = int(os.getenv("FILTER_BATCH_SIZE", "10"))
FILTER_CONCURRENCY = int(os.getenv("FILTER_CONCURRENCY", "5"))

def _chunk_list(items: list, chunk_size: int) -> list[list]:
    return [items[i : i + chunk_size] for i in range(0, len(items), chunk_size)]

async def _filter_single_batch(
    batch: list[CompanyInput],
    icp_description: str,
    semaphore: asyncio.Semaphore,
    batch_index: int,
) -> list[CompanyInput]:

    async with semaphore:
        logger.info("Categorizing batch %d (%d companies)", batch_index, len(batch))

        batch_dicts = [
            {
                "company_name": c["company_name"],
                "company_domain": c.get("company_domain"),
                "summary": c.get("summary", ""),
            }
            for c in batch
        ]

        try:
            categorized_results = await llm_adapter.filter_companies_batch(
                companies=batch_dicts,
                icp_description=icp_description,
            )
        except Exception:
            logger.exception("Categorization batch %d failed. Keeping all companies.", batch_index)
            return list(batch)

        result: list[CompanyInput] = []

        for company in categorized_results:
            if not isinstance(company, dict): continue
            
            name = company.get("company_name", "")
            cat = company.get("fit_category", "NO_FIT")
            reason = company.get("reason", "")
            
            if not name: continue

            logger.info("Company: %s | Category: %s | Reason: %s", name, cat, reason)

            # هنكمل بحث عميق بس لو الشركة معاها Category عالي أو متوسط
            if cat in ["HIGH_FIT", "POTENTIAL_FIT"]:
                result.append(
                    CompanyInput(
                        company_name=name,
                        company_domain=company.get("company_domain"),
                        summary=company.get("summary"),
                    )
                )

        logger.info("Batch %d: %d/%d companies moved to deep research", batch_index, len(result), len(batch))
        return result

async def filter_agent_node(state: OrchestratorState):
    companies = state.get("companies", [])
    icp_description = (state.get("icp_description", "") or "").strip()

    if not icp_description:
        logger.info("No ICP description. Bypassing Categorizer.")
        return {"filtered_companies": list(companies)}

    logger.info("Categorizing %d companies against ICP", len(companies))

    batches = _chunk_list(companies, FILTER_BATCH_SIZE)
    semaphore = asyncio.Semaphore(FILTER_CONCURRENCY)

    tasks = [
        _filter_single_batch(
            batch=batch,
            icp_description=icp_description,
            semaphore=semaphore,
            batch_index=i,
        )
        for i, batch in enumerate(batches)
    ]

    batch_results = await asyncio.gather(*tasks)

    filtered: list[CompanyInput] = []
    for batch_result in batch_results:
        filtered.extend(batch_result)

    logger.info("Categorization complete: %d/%d companies passed to deep research", len(filtered), len(companies))

    return {"filtered_companies": filtered}