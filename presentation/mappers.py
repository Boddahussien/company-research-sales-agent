"""Mappings between HTTP schemas and application DTOs."""

from application.dtos import ResearchRequestDTO, ResearchResponseDTO
from presentation.schemas import ResearchRequestSchema, ResearchResponseSchema


def to_research_request_dto(
    request: ResearchRequestSchema,
) -> ResearchRequestDTO:
    return ResearchRequestDTO(
        company_name=request.company_name,
        company_domain=request.company_domain,
    )


def to_research_response_schema(
    response: ResearchResponseDTO,
) -> ResearchResponseSchema:
    return ResearchResponseSchema(markdown=response.markdown)
