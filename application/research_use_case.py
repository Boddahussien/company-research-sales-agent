# =========================================================
# application/research_use_case.py
# =========================================================

"""
Application-facing entry point for the research workflow.

Supports:
    - Single-company synchronous research (existing)
    - Batch asynchronous research with task polling (new)
"""

import asyncio
import logging
import uuid

from application.dtos import (
    ResearchRequestDTO,
    ResearchResponseDTO,
    BatchResearchRequestDTO,
    BatchResearchResponseDTO,
    CompanyResultDTO,
)

from graph import (
    research_graph,
    orchestrator_graph,
)

from graph.state import CompanyInput

from infrastructure.cache import research_cache

from models.research_state import ResearchState


logger = logging.getLogger(__name__)


# =========================================================
# IN-MEMORY TASK STORE
# =========================================================

class TaskStore:
    """
    Simple in-memory store for background task tracking.

    For production, replace with Redis or a database.
    """

    def __init__(self):
        self._tasks: dict[
            str,
            BatchResearchResponseDTO,
        ] = {}

    def create(
        self,
        task_id: str,
        total: int,
    ) -> BatchResearchResponseDTO:

        task = BatchResearchResponseDTO(
            task_id=task_id,
            status="pending",
            total=total,
        )

        self._tasks[task_id] = task

        return task

    def get(
        self,
        task_id: str,
    ) -> BatchResearchResponseDTO | None:

        return self._tasks.get(task_id)

    def update(
        self,
        task_id: str,
        **kwargs,
    ) -> None:

        task = self._tasks.get(task_id)

        if task is None:
            return

        for key, value in kwargs.items():
            if hasattr(task, key):
                setattr(task, key, value)


task_store = TaskStore()


# =========================================================
# USE CASE
# =========================================================

class ResearchUseCase:
    """Application-facing entry point for the research workflow."""

    # -------------------------------------------------
    # SINGLE COMPANY (existing behavior, with cache)
    # -------------------------------------------------

    async def execute(
        self,
        request: ResearchRequestDTO,
    ) -> ResearchResponseDTO:
        """
        Research a single company.

        Checks the cache first. If a cached report
        exists, returns it immediately.
        """

        # Cache check
        cached = research_cache.get(
            company_name=request.company_name,
            company_domain=request.company_domain,
        )

        if cached is not None:

            logger.info(
                "Returning cached report for %s",
                request.company_name,
            )

            return ResearchResponseDTO(
                markdown=cached.report,
            )

        # Run the deep research sub-graph
        state = ResearchState(
            company_name=request.company_name,
            company_domain=request.company_domain,
        )

        result = await research_graph.ainvoke(
            state
        )

        return ResearchResponseDTO(
            markdown=result["report"],
        )

    # -------------------------------------------------
    # BATCH (new)
    # -------------------------------------------------

    def submit_batch(
        self,
        request: BatchResearchRequestDTO,
    ) -> BatchResearchResponseDTO:
        """
        Submit a batch of companies for research.

        Returns a task_id immediately for polling.
        The actual research runs as a background task.
        """

        task_id = str(uuid.uuid4())

        task = task_store.create(
            task_id=task_id,
            total=len(request.companies),
        )

        logger.info(
            "Batch task %s created: %d companies",
            task_id,
            len(request.companies),
        )

        return task

    async def run_batch(
        self,
        task_id: str,
        request: BatchResearchRequestDTO,
    ) -> None:
        """
        Execute the batch research pipeline.

        This runs as a background coroutine. Updates
        the task store as it progresses.
        """

        try:

            task_store.update(
                task_id,
                status="running",
            )

            # Build the orchestrator input
            companies: list[CompanyInput] = [
                CompanyInput(
                    company_name=c.company_name,
                    company_domain=c.company_domain,
                )
                for c in request.companies
            ]

            logger.info(
                "Batch %s: starting orchestrator "
                "with %d companies",
                task_id,
                len(companies),
            )

            result = await orchestrator_graph.ainvoke(
                {
                    "companies": companies,
                    "icp_description": (
                        request.icp_description
                    ),
                }
            )

            # Convert results to DTOs
            results = result.get(
                "results",
                [],
            )

            company_results = [
                CompanyResultDTO(
                    company_name=r.get(
                        "company_name",
                        "",
                    ),
                    company_domain=r.get(
                        "company_domain",
                    ),
                    report=r.get(
                        "report",
                        "",
                    ),
                    lookalikes=r.get(
                        "lookalikes",
                        [],
                    ),
                    from_cache=r.get(
                        "from_cache",
                        False,
                    ),
                )
                for r in results
                if isinstance(r, dict)
            ]

            task_store.update(
                task_id,
                status="completed",
                completed=len(company_results),
                results=company_results,
            )

            logger.info(
                "Batch %s: completed with %d results",
                task_id,
                len(company_results),
            )

        except Exception as exc:

            logger.exception(
                "Batch %s: failed",
                task_id,
            )

            task_store.update(
                task_id,
                status="failed",
                error=str(exc),
            )

    # -------------------------------------------------
    # TASK STATUS
    # -------------------------------------------------

    def get_task_status(
        self,
        task_id: str,
    ) -> BatchResearchResponseDTO | None:
        """
        Get the current status of a batch task.

        Returns None if the task_id is not found.
        """

        return task_store.get(task_id)