# =========================================================
# infrastructure/aurai_llm.py
# =========================================================

import json
import logging
import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import BaseModel, Field

from domain.ports import (
    LLMPort,
    ResearchEvaluation,
)

from prompts import (
    RESEARCH_SYSTEM_PROMPT,
    RESEARCH_USER_PROMPT,
    RESEARCH_EVALUATOR_SYSTEM_PROMPT,
    RESEARCH_EVALUATOR_USER_PROMPT,
    ICP_FILTER_SYSTEM_PROMPT,
    ICP_FILTER_USER_PROMPT,
    DISCOVERY_SYSTEM_PROMPT,
    DISCOVERY_USER_PROMPT,
)


load_dotenv()

logger = logging.getLogger(__name__)


# =========================================================
# PYDANTIC SCHEMAS FOR STRUCTURED OUTPUT
# =========================================================

class ResearchEvaluationOutput(BaseModel):
    decision: str = Field(description="SUFFICIENT or RESEARCH_MORE")
    missing_information: list[str] = Field(description="List of missing important information")
    research_area: str = Field(description="The primary research area that is missing")
    recommended_query: str = Field(description="One specific query to find missing info")
    reason: str = Field(description="Reasoning for the decision")

class FilterCompanyOutput(BaseModel):
    company_name: str
    company_domain: str | None
    fit_category: str = Field(description="Must be exactly one of: HIGH_FIT, POTENTIAL_FIT, NO_FIT")
    reason: str

class FilterBatchOutput(BaseModel):
    relevant_companies: list[FilterCompanyOutput]

class LookalikeCompanyOutput(BaseModel):
    company_name: str
    company_domain: str | None
    reason: str

class DiscoveryOutput(BaseModel):
    lookalikes: list[LookalikeCompanyOutput]


class AuraiLLMAdapter(LLMPort):
    """
    LLM adapter using Aurai through the
    OpenAI-compatible API.
    """

    def __init__(self):

        api_key = os.getenv("OPENAI_API_KEY")
        base_url = os.getenv("OPENAI_BASE_URL")

        if not api_key:
            raise ValueError("OPENAI_API_KEY is not configured.")

        if not base_url:
            raise ValueError("OPENAI_BASE_URL is not configured.")

        self.llm = ChatOpenAI(
            model="Aurai-3.0",
            api_key=api_key,
            base_url=base_url,
            temperature=0,
        )

    async def decide_next_action(
        self,
        company_name: str,
        company_domain: str | None,
        research_context: str,
        messages: list | None = None,
    ):
        """
        Ask Aurai whether additional external research
        should be performed.
        """

        from infrastructure.tools.search_tools import search_company

        llm_with_tools = self.llm.bind_tools([search_company])

        if messages:
            conversation = list(messages)
        else:
            conversation = [
                SystemMessage(content="""
You are an autonomous B2B company research agent.
Use the search_company tool when external evidence is required.
Do not invent information.
Perform targeted research only when important information is missing.
When enough evidence has been collected, do not call the search tool again.
Always preserve the original company name and company domain when calling search_company.
"""),
                HumanMessage(content=(
                    f"Company Name: {company_name}\n"
                    f"Company Domain: {company_domain or 'N/A'}\n\n"
                    "Current research:\n"
                    f"{research_context or 'No research yet.'}\n\n"
                    "Decide whether more research is required."
                ))
            ]

        if not conversation:
            raise ValueError("Research conversation is empty.")

        return await llm_with_tools.ainvoke(conversation)

    async def evaluate_research(
        self,
        company_name: str,
        company_domain: str | None,
        research_context: str,
        evaluation_history: list[dict] | None = None,
    ) -> ResearchEvaluation:
        """
        Evaluate whether the collected research is sufficient.
        """

        history = evaluation_history or []
        history_text = json.dumps(history, ensure_ascii=False, indent=2) if history else "No previous evaluations."

        messages = [
            SystemMessage(content=RESEARCH_EVALUATOR_SYSTEM_PROMPT),
            HumanMessage(content=(
                RESEARCH_EVALUATOR_USER_PROMPT.format(
                    company_name=company_name,
                    company_domain=(company_domain or "N/A"),
                    content=(research_context or "No research evidence collected.")
                )
                + "\n\n"
                + "==================================================\n"
                + "PREVIOUS EVALUATION HISTORY\n"
                + "==================================================\n\n"
                + history_text
                + "\n\n"
                + "Do not repeat a research direction that has already been attempted."
            ))
        ]

        logger.info("Running research evaluator (structured output)")

        llm_structured = self.llm.with_structured_output(ResearchEvaluationOutput)
        response = await llm_structured.ainvoke(messages)

        decision = response.decision
        recommended_query = response.recommended_query

        if decision not in {"SUFFICIENT", "RESEARCH_MORE"}:
            decision = "SUFFICIENT"

        if decision == "SUFFICIENT":
            recommended_query = ""
        if decision == "RESEARCH_MORE" and not recommended_query:
            logger.warning("Evaluator requested more research without providing a query.")
            decision = "SUFFICIENT"

        evaluation: ResearchEvaluation = {
            "decision": decision,
            "missing_information": response.missing_information,
            "research_area": response.research_area,
            "recommended_query": recommended_query,
            "reason": response.reason,
        }

        logger.info(
            "Research evaluation decision=%s area=%s query=%s",
            decision,
            evaluation["research_area"],
            recommended_query,
        )

        return evaluation

    async def generate_report(
        self,
        company_name: str,
        company_domain: str | None,
        content: str,
    ) -> str:

        messages = [
            SystemMessage(content=RESEARCH_SYSTEM_PROMPT),
            HumanMessage(content=RESEARCH_USER_PROMPT.format(
                company_name=company_name,
                company_domain=(company_domain or "N/A"),
                content=content,
            ))
        ]

        response = await self.llm.ainvoke(messages)
        return response.content

    # -------------------------------------------------
    # ICP Filter (Categorizer)
    # -------------------------------------------------

    async def filter_companies_batch(
        self,
        companies: list[dict],
        icp_description: str,
    ) -> list[dict]:
        """
        Filter a batch of companies against an ICP by categorizing them.
        Uses structured output.
        """

        companies_json = json.dumps(companies, ensure_ascii=False, indent=2)

        messages = [
            SystemMessage(content=ICP_FILTER_SYSTEM_PROMPT),
            HumanMessage(content=ICP_FILTER_USER_PROMPT.format(
                icp_description=icp_description,
                companies_json=companies_json,
            ))
        ]

        logger.info("Running ICP Categorizer on %d companies (structured output)", len(companies))

        llm_structured = self.llm.with_structured_output(FilterBatchOutput)
        response = await llm_structured.ainvoke(messages)

        categorized = [
            {
                "company_name": c.company_name,
                "company_domain": c.company_domain,
                "fit_category": c.fit_category,
                "reason": c.reason
            }
            for c in response.relevant_companies
        ]

        logger.info(
            "ICP Categorizer: processed %d companies",
            len(categorized),
        )

        return categorized

    # -------------------------------------------------
    # Discovery / Lookalike
    # -------------------------------------------------

    async def discover_lookalikes(
        self,
        company_name: str,
        company_domain: str | None,
        report: str,
    ) -> list[dict]:
        """
        Generate lookalike company suggestions.
        """

        messages = [
            SystemMessage(content=DISCOVERY_SYSTEM_PROMPT),
            HumanMessage(content=DISCOVERY_USER_PROMPT.format(
                company_name=company_name,
                company_domain=(company_domain or "N/A"),
                report=report,
            ))
        ]

        logger.info("Running discovery for %s (structured output)", company_name)

        llm_structured = self.llm.with_structured_output(DiscoveryOutput)
        response = await llm_structured.ainvoke(messages)

        lookalikes = [
            {
                "company_name": l.company_name,
                "company_domain": l.company_domain,
                "reason": l.reason
            }
            for l in response.lookalikes
        ]

        logger.info(
            "Discovery: found %d lookalikes for %s",
            len(lookalikes),
            company_name,
        )

        return lookalikes