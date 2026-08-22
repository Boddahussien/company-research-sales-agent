from application.dtos import (
    ResearchRequestDTO,
    ResearchResponseDTO,
)

from graph import research_graph

from models.research_state import ResearchState


class ResearchUseCase:
    """Application-facing entry point for the research workflow."""

    async def execute(
        self,
        request: ResearchRequestDTO,
    ) -> ResearchResponseDTO:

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