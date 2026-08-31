"""HTTP request/response schemas.

These models define the public API contract and are deliberately kept out of
application/domain code.
"""

from pydantic import BaseModel, Field


class ResearchRequestSchema(BaseModel):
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


class ResearchResponseSchema(BaseModel):
    markdown: str = Field(
        description="Generated research report in Markdown format"
    )


# =========================================================
# BATCH SCHEMAS
# =========================================================


class CompanyInputSchema(BaseModel):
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


class BatchResearchRequestSchema(BaseModel):
    companies: list[CompanyInputSchema] = Field(
        min_length=1,
        description="List of companies to research",
    )
    icp_description: str = Field(
        default="",
        max_length=5000,
        description=(
            "Free-text Ideal Customer Profile description. "
            "When provided, the Filter Agent evaluates "
            "each company against this ICP. When empty, "
            "all companies proceed directly to research."
        ),
    )


class CompanyResultSchema(BaseModel):
    company_name: str
    company_domain: str | None = None
    report: str = ""
    lookalikes: list[dict] = Field(
        default_factory=list,
    )
    from_cache: bool = False


class BatchTaskResponseSchema(BaseModel):
    task_id: str = Field(
        description="Unique task identifier for polling",
    )
    status: str = Field(
        description="pending | running | completed | failed",
    )
    total: int = Field(
        description="Total number of companies submitted",
    )
    completed: int = Field(
        default=0,
        description="Number of companies processed",
    )
    results: list[CompanyResultSchema] = Field(
        default_factory=list,
        description="Research results",
    )
    error: str | None = Field(
        default=None,
        description="Error message if status is failed",
    )
