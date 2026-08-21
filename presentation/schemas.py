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
