from pydantic import BaseModel, Field


class ResearchState(BaseModel):
    company_name: str
    company_domain: str | None = None

    search_results: list[dict] = Field(default_factory=list)

    scraped_urls: list[str] = Field(default_factory=list)

    scraped_content: str = ""

    research_context: str = ""

    report: str = ""

    messages: list = Field(default_factory=list)

    iteration: int = 0

    evaluation: dict = Field(default_factory=dict)

    evaluation_history: list[dict] = Field(default_factory=list)