"""app.py — FastAPI application with the /research endpoint."""

import logging

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException

from models.research import (
    ResearchRequest,
    ResearchResponse,
)

from graph import research_graph


load_dotenv()


logging.basicConfig(
    level=logging.INFO
)

logger = logging.getLogger(__name__)


app = FastAPI(
    title="Company Research Agent"
)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "company-research-agent",
    }


@app.post(
    "/research",
    response_model=ResearchResponse,
)
async def research(
    request: ResearchRequest,
) -> ResearchResponse:
    """
    Analyze a company using the LangGraph
    research pipeline.
    """

    logger.info(
        "Starting research for company=%s domain=%s",
        request.company_name,
        request.company_domain,
    )

    try:

        result = await research_graph.ainvoke(
            {
                "company_name": request.company_name,

                "company_domain": (
                    request.company_domain
                ),

                "search_results": [],

                "scraped_urls": [],

                "scraped_content": "",

                "research_context": "",

                "report": "",

                "iteration": 0,

                "messages": [],

                "evaluation": {},

                "evaluation_history": [],
            }
        )

        logger.info(
            "Research graph completed"
        )

        report = result.get(
            "report"
        )

        if not report:

            logger.error(
                "Research graph completed without a report"
            )

            raise HTTPException(
                status_code=500,
                detail=(
                    "Research completed but "
                    "no report was generated."
                ),
            )

        logger.info(
            "Returning research report"
        )

        return ResearchResponse(
            markdown=report
        )

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "Research failed for '%s'",
            request.company_name,
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Research failed. "
                "Please check the server logs."
            ),
        )