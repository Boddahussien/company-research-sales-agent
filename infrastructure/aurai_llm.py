# =========================================================
# infrastructure/aurai_llm.py
# =========================================================

import json
import logging
import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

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


class AuraiLLMAdapter(LLMPort):
    """
    LLM adapter using Aurai through the
    OpenAI-compatible API.
    """

    def __init__(self):

        api_key = os.getenv(
            "OPENAI_API_KEY"
        )

        base_url = os.getenv(
            "OPENAI_BASE_URL"
        )

        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY is not configured."
            )

        if not base_url:
            raise ValueError(
                "OPENAI_BASE_URL is not configured."
            )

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

        This method supports LangChain tool calling.
        """

        from infrastructure.tools.search_tools import (
            search_company,
        )

        llm_with_tools = self.llm.bind_tools(
            [search_company]
        )

        if messages:

            conversation = list(
                messages
            )

        else:

            conversation = [
                {
                    "role": "system",
                    "content": """
You are an autonomous B2B company research agent.

Use the search_company tool when external evidence
is required.

Do not invent information.

Perform targeted research only when important
information is missing.

When enough evidence has been collected,
do not call the search tool again.

Always preserve the original company name and
company domain when calling search_company.
""",
                },
                {
                    "role": "user",
                    "content": (
                        f"Company Name: {company_name}\n"
                        f"Company Domain: "
                        f"{company_domain or 'N/A'}\n\n"
                        "Current research:\n"
                        f"{research_context or 'No research yet.'}\n\n"
                        "Decide whether more research is required."
                    ),
                },
            ]

        if not conversation:

            raise ValueError(
                "Research conversation is empty."
            )

        has_user_message = any(
            getattr(
                message,
                "type",
                None,
            )
            in {
                "human",
                "user",
            }
            for message in conversation
        )

        if not has_user_message:

            raise ValueError(
                "Research conversation does not contain "
                "a user message."
            )

        return await llm_with_tools.ainvoke(
            conversation
        )

    async def evaluate_research(
        self,
        company_name: str,
        company_domain: str | None,
        research_context: str,
        evaluation_history: list[dict] | None = None,
    ) -> ResearchEvaluation:
        """
        Evaluate whether the collected research is
        sufficient for the final report.

        The evaluator does NOT use tools.

        It evaluates the current evidence and recommends
        one focused research query when important
        information is missing.
        """

        history = (
            evaluation_history
            or []
        )

        if history:

            history_text = json.dumps(
                history,
                ensure_ascii=False,
                indent=2,
            )

        else:

            history_text = (
                "No previous evaluations."
            )

        prompt = (
            RESEARCH_EVALUATOR_SYSTEM_PROMPT
            + "\n\n"
            + RESEARCH_EVALUATOR_USER_PROMPT.format(
                company_name=company_name,
                company_domain=(
                    company_domain
                    or "N/A"
                ),
                content=(
                    research_context
                    or "No research evidence collected."
                ),
            )
            + "\n\n"
            + "==================================================\n"
            + "PREVIOUS EVALUATION HISTORY\n"
            + "==================================================\n\n"
            + history_text
            + "\n\n"
            + "Do not repeat a research direction that "
              "has already been attempted."
        )

        logger.info(
            "Running research evaluator"
        )

        response = await self.llm.ainvoke(
            prompt
        )

        raw_content = response.content

        if not raw_content:
            raise ValueError(
                "Research evaluator returned empty content."
            )

        # -------------------------------------------------
        # Handle possible Markdown JSON fences.
        # -------------------------------------------------

        cleaned = raw_content.strip()

        if cleaned.startswith(
            "```json"
        ):

            cleaned = cleaned[
                7:
            ]

        elif cleaned.startswith(
            "```"
        ):

            cleaned = cleaned[
                3:
            ]

        if cleaned.endswith(
            "```"
        ):

            cleaned = cleaned[
                :-3
            ]

        cleaned = cleaned.strip()

        try:

            evaluation = json.loads(
                cleaned
            )

        except json.JSONDecodeError as exc:

            logger.error(
                "Evaluator returned invalid JSON: %s",
                raw_content,
            )

            raise ValueError(
                "Research evaluator returned invalid JSON."
            ) from exc

        if not isinstance(
            evaluation,
            dict,
        ):

            raise ValueError(
                "Research evaluator output must be a JSON object."
            )

        decision = evaluation.get(
            "decision"
        )

        if decision not in {
            "SUFFICIENT",
            "RESEARCH_MORE",
        }:

            raise ValueError(
                "Evaluator decision must be "
                "SUFFICIENT or RESEARCH_MORE."
            )

        missing_information = evaluation.get(
            "missing_information",
            [],
        )

        if not isinstance(
            missing_information,
            list,
        ):

            missing_information = [
                str(
                    missing_information
                )
            ]

        research_area = str(
            evaluation.get(
                "research_area",
                "",
            )
            or ""
        )

        recommended_query = str(
            evaluation.get(
                "recommended_query",
                "",
            )
            or ""
        )

        reason = str(
            evaluation.get(
                "reason",
                "",
            )
            or ""
        )

        # -------------------------------------------------
        # Safety normalization.
        # -------------------------------------------------

        if decision == "SUFFICIENT":

            recommended_query = ""

        if decision == "RESEARCH_MORE" and not recommended_query:

            logger.warning(
                "Evaluator requested more research "
                "without providing a query."
            )

            decision = "SUFFICIENT"

        evaluation: ResearchEvaluation = {
            "decision": decision,
            "missing_information": [
                str(item)
                for item in missing_information
            ],
            "research_area": research_area,
            "recommended_query": recommended_query,
            "reason": reason,
        }

        logger.info(
            "Research evaluation decision=%s area=%s query=%s",
            decision,
            research_area,
            recommended_query,
        )

        return evaluation

    async def generate_report(
        self,
        company_name: str,
        company_domain: str | None,
        content: str,
    ) -> str:

        prompt = (
            RESEARCH_SYSTEM_PROMPT
            + "\n\n"
            + RESEARCH_USER_PROMPT.format(
                company_name=company_name,
                company_domain=(
                    company_domain
                    or "N/A"
                ),
                content=content,
            )
        )

        response = await self.llm.ainvoke(
            prompt
        )

        return response.content

    # -------------------------------------------------
    # JSON response cleaning helper
    # -------------------------------------------------

    @staticmethod
    def _clean_json_response(
        raw_content: str,
    ) -> dict:
        """
        Parse a JSON response from the LLM.

        Handles optional Markdown JSON fences.
        """

        if not raw_content:
            raise ValueError(
                "LLM returned empty content."
            )

        cleaned = raw_content.strip()

        if cleaned.startswith(
            "```json"
        ):
            cleaned = cleaned[7:]

        elif cleaned.startswith(
            "```"
        ):
            cleaned = cleaned[3:]

        if cleaned.endswith(
            "```"
        ):
            cleaned = cleaned[:-3]

        cleaned = cleaned.strip()

        try:
            result = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            logger.error(
                "LLM returned invalid JSON: %s",
                raw_content[:500],
            )
            raise ValueError(
                "LLM returned invalid JSON."
            ) from exc

        if not isinstance(result, dict):
            raise ValueError(
                "LLM output must be a JSON object."
            )

        return result

    # -------------------------------------------------
    # ICP Filter
    # -------------------------------------------------

    async def filter_companies_batch(
        self,
        companies: list[dict],
        icp_description: str,
    ) -> list[dict]:
        """
        Filter a batch of companies against an ICP.

        Expects a batch of up to 10 companies.
        Returns only the relevant ones.
        """

        companies_json = json.dumps(
            companies,
            ensure_ascii=False,
            indent=2,
        )

        prompt = (
            ICP_FILTER_SYSTEM_PROMPT
            + "\n\n"
            + ICP_FILTER_USER_PROMPT.format(
                icp_description=icp_description,
                companies_json=companies_json,
            )
        )

        logger.info(
            "Running ICP filter on %d companies",
            len(companies),
        )

        response = await self.llm.ainvoke(
            prompt
        )

        result = self._clean_json_response(
            response.content
        )

        relevant = result.get(
            "relevant_companies",
            [],
        )

        if not isinstance(relevant, list):
            relevant = []

        logger.info(
            "ICP filter: %d/%d companies passed",
            len(relevant),
            len(companies),
        )

        return relevant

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
        Generate lookalike company suggestions
        based on a completed research report.
        """

        prompt = (
            DISCOVERY_SYSTEM_PROMPT
            + "\n\n"
            + DISCOVERY_USER_PROMPT.format(
                company_name=company_name,
                company_domain=(
                    company_domain or "N/A"
                ),
                report=report,
            )
        )

        logger.info(
            "Running discovery for %s",
            company_name,
        )

        response = await self.llm.ainvoke(
            prompt
        )

        result = self._clean_json_response(
            response.content
        )

        lookalikes = result.get(
            "lookalikes",
            [],
        )

        if not isinstance(lookalikes, list):
            lookalikes = []

        logger.info(
            "Discovery: found %d lookalikes for %s",
            len(lookalikes),
            company_name,
        )

        return lookalikes