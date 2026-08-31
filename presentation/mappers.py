"""Mappings between HTTP schemas and application DTOs."""

from application.dtos import (
    ResearchRequestDTO,
    ResearchResponseDTO,
    BatchResearchRequestDTO,
    BatchResearchResponseDTO,
    CompanyInputDTO,
    CompanyResultDTO,
)

from presentation.schemas import (
    ResearchRequestSchema,
    ResearchResponseSchema,
    BatchResearchRequestSchema,
    BatchTaskResponseSchema,
    CompanyResultSchema,
)


# =========================================================
# SINGLE COMPANY MAPPERS (existing)
# =========================================================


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
    return ResearchResponseSchema(
        markdown=response.markdown,
    )


# =========================================================
# BATCH MAPPERS (new)
# =========================================================


def to_batch_request_dto(
    request: BatchResearchRequestSchema,
) -> BatchResearchRequestDTO:
    return BatchResearchRequestDTO(
        companies=[
            CompanyInputDTO(
                company_name=c.company_name,
                company_domain=c.company_domain,
            )
            for c in request.companies
        ],
        icp_description=request.icp_description,
    )


def to_batch_task_response_schema(
    response: BatchResearchResponseDTO,
) -> BatchTaskResponseSchema:
    return BatchTaskResponseSchema(
        task_id=response.task_id,
        status=response.status,
        total=response.total,
        completed=response.completed,
        results=[
            CompanyResultSchema(
                company_name=r.company_name,
                company_domain=r.company_domain,
                report=r.report,
                lookalikes=r.lookalikes,
                from_cache=r.from_cache,
            )
            for r in response.results
        ],
        error=response.error,
    )
