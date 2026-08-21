"""Application DTOs.

These objects belong to the application boundary and are intentionally
independent from FastAPI/Pydantic HTTP schemas.
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ResearchRequestDTO:
    company_name: str
    company_domain: str | None = None


@dataclass(frozen=True, slots=True)
class ResearchResponseDTO:
    markdown: str
