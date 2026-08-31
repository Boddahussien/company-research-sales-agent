from pydantic import BaseModel, Field


class ResearchRequestDTO(BaseModel):
    company_name: str = Field(
        min_length=2,
        max_length=100,
        description="Name of the company to research",
    )

    company_domain: str | None = Field(
        default=None,
        max_length=200,
        description="Optional website domain",
    )


class ResearchResponseDTO(BaseModel):
    markdown: str = Field(
        description="Generated research report in Markdown format",
    )


# =========================================================
# BATCH DTOs
# =========================================================


class CompanyInputDTO(BaseModel):
    company_name: str = Field(
        min_length=2,
        max_length=100,
        description="Name of the company",
    )

    company_domain: str | None = Field(
        default=None,
        max_length=200,
        description="Optional website domain",
    )


class BatchResearchRequestDTO(BaseModel):
    companies: list[CompanyInputDTO] = Field(
        min_length=1,
        description="List of companies to research",
    )

    icp_description: str = Field(
        default="",
        max_length=5000,
        description=(
            "Free-text Ideal Customer Profile description. "
            "When provided, the Filter Agent evaluates "
            "each company against this ICP before deep "
            "research. When empty, all companies proceed "
            "directly to research."
        ),
    )


class CompanyResultDTO(BaseModel):
    company_name: str
    company_domain: str | None = None
    report: str = ""
    lookalikes: list[dict] = Field(
        default_factory=list,
    )
    from_cache: bool = False


class BatchResearchResponseDTO(BaseModel):
    task_id: str = Field(
        description="Unique identifier for polling",
    )

    status: str = Field(
        description="pending | running | completed | failed",
    )

    total: int = Field(
        description="Total number of companies submitted",
    )

    completed: int = Field(
        default=0,
        description="Number of companies processed so far",
    )

    results: list[CompanyResultDTO] = Field(
        default_factory=list,
        description="Research results (populated when complete)",
    )

    error: str | None = Field(
        default=None,
        description="Error message if status is failed",
    )