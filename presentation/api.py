import asyncio
import logging

from fastapi import (
    APIRouter,
    BackgroundTasks,
    HTTPException,
)

from application.dtos import (
    ResearchRequestDTO,
    ResearchResponseDTO,
    BatchResearchRequestDTO,
)

from application.research_use_case import ResearchUseCase

from presentation.schemas import (
    BatchResearchRequestSchema,
    BatchTaskResponseSchema,
)

from presentation.mappers import (
    to_batch_request_dto,
    to_batch_task_response_schema,
)


logger = logging.getLogger(__name__)


router = APIRouter()


research_use_case = ResearchUseCase()


# =========================================================
# EXISTING ENDPOINT (preserved)
# =========================================================


@router.get("/health")
def health():
    return {
        "status": "ok",
        "service": "company-research-agent",
    }


@router.post(
    "/research",
    response_model=ResearchResponseDTO,
)
async def research(
    request: ResearchRequestDTO,
):
    return await research_use_case.execute(
        request
    )


# =========================================================
# BATCH ENDPOINTS (new)
# =========================================================


@router.post(
    "/research/batch",
    response_model=BatchTaskResponseSchema,
    status_code=202,
)
async def submit_batch(
    request: BatchResearchRequestSchema,
    background_tasks: BackgroundTasks,
):
    """
    Submit a batch of companies for research.

    Returns a task_id immediately (HTTP 202 Accepted).
    The research pipeline runs asynchronously in the
    background.

    Poll GET /research/batch/{task_id} for progress.
    """

    dto = to_batch_request_dto(request)

    task = research_use_case.submit_batch(dto)

    # Schedule the batch execution as a background task.
    # FastAPI BackgroundTasks run after the response
    # is sent but within the same event loop.
    background_tasks.add_task(
        research_use_case.run_batch,
        task_id=task.task_id,
        request=dto,
    )

    logger.info(
        "Batch %s submitted (%d companies)",
        task.task_id,
        len(request.companies),
    )

    return to_batch_task_response_schema(task)


@router.get(
    "/research/batch/{task_id}",
    response_model=BatchTaskResponseSchema,
)
def get_batch_status(
    task_id: str,
):
    """
    Poll the status of a batch research task.

    Returns the current status, completed count,
    and results when available.
    """

    task = research_use_case.get_task_status(
        task_id
    )

    if task is None:

        raise HTTPException(
            status_code=404,
            detail=(
                f"Task {task_id} not found."
            ),
        )

    return to_batch_task_response_schema(task)