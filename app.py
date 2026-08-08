"""app.py — FastAPI application with the /research endpoint."""

import logging

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from models.research import ResearchRequest, ResearchResponse
from graph import research_graph

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Company Research Agent")

@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "company-research-agent",
    }


@app.post("/research", response_model=ResearchResponse)
async def research(request: ResearchRequest) -> ResearchResponse:
    """Analyze a company using the LangGraph research pipeline."""

    try:
        result = await research_graph.ainvoke(
            {
                "company_name": request.company_name,
                "company_domain": request.company_domain,
                "search_results": [],
                "scraped_content": "",
                "report": "",
            }
        )

        return ResearchResponse(
            markdown=result["report"]
        )

    except ValueError as e:
        raise HTTPException(
            status_code=422,
            detail=str(e),
        )

    except Exception:
        logger.exception(
            "Research failed for '%s'",
            request.company_name,
        )

        raise HTTPException(
            status_code=500,
            detail="Research failed. Please try again later.",
        )
