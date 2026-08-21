"""FastAPI HTTP adapter."""

import logging

from fastapi import APIRouter, HTTPException

from application.research_use_case import ResearchUseCase
from presentation.mappers import (
    to_research_request_dto,
    to_research_response_schema,
)
from presentation.schemas import ResearchRequestSchema, ResearchResponseSchema

logger = logging.getLogger(__name__)

router = APIRouter()
research_use_case = ResearchUseCase()


@router.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "company-research-agent",
    }


@router.post("/research", response_model=ResearchResponseSchema)
async def research(
    request: ResearchRequestSchema,
) -> ResearchResponseSchema:
    """Handle the HTTP request and delegate to the application use case."""

    dto = to_research_request_dto(request)

    try:
        response = await research_use_case.execute(dto)
        return to_research_response_schema(response)

    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    except Exception:
        logger.exception(
            "Research failed for '%s'",
            dto.company_name,
        )
        raise HTTPException(
            status_code=500,
            detail="Research failed. Please try again later.",
        ) from None
