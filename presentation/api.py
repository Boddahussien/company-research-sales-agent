from fastapi import APIRouter

from application.dtos import (
    ResearchRequestDTO,
    ResearchResponseDTO,
)

from application.research_use_case import ResearchUseCase


router = APIRouter()


research_use_case = ResearchUseCase()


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