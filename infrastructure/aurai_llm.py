import os

from langchain_openai import ChatOpenAI

from domain.ports import LLMPort
from prompts import RESEARCH_SYSTEM_PROMPT, RESEARCH_USER_PROMPT


class AuraiLLMAdapter(LLMPort):
    """LLM adapter using Aurai through the OpenAI-compatible API."""

    def __init__(self):
        self.llm = ChatOpenAI(
            model="Aurai-3.0",
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL"),
            temperature=0,
        )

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
                company_domain=company_domain or "N/A",
                content=content,
            )
        )

        response = await self.llm.ainvoke(prompt)

        return response.content