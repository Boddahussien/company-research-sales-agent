# Company Research Sales Agent

An AI-powered B2B company research agent that takes a company name/domain, researches the company using multiple web-search providers, scrapes relevant pages, evaluates research completeness, performs additional focused research when needed, and generates a structured Markdown sales-intelligence report.

## Overview

The agent is designed for B2B sales research and lead qualification.

The workflow uses LangGraph to orchestrate an iterative research process. Instead of performing one fixed search-and-scrape pipeline, the researcher and evaluator can repeat focused research cycles when important information is still missing.

### High-Level Workflow

```text
Company Name + Domain
        |
        v
    Researcher
        |
        v
   Search Tool
        |
        v
 Collect Search Results
        |
        v
      Scrape
        |
        v
    Evaluator
        |
        +----------------------+
        |                      |
        | RESEARCH_MORE        | Sufficient
        v                      v
    Researcher               Report
        |                      |
        +----------<-----------+
                               |
                               v
                              END
```

The graph supports up to 3 complete research cycles.

## Features

- Multi-provider web search using SerpAPI and Exa.
- Search result aggregation.
- Duplicate URL removal.
- Autonomous LangGraph research workflow.
- Evaluator-driven additional research.
- Focused follow-up search queries.
- Preservation of the original company name and domain across research cycles.
- Scraping with Firecrawl.
- Scrape URL deduplication.
- Limits on the number of scraped URLs.
- Limits on research context size.
- LLM-based sales intelligence report generation through an OpenAI-compatible Aurai endpoint.
- FastAPI REST API.
- Pydantic request and response validation.
- Health-check endpoint.
- Lightweight layered architecture.
- Adapter-based infrastructure for external services.
- Automated tests for the application and infrastructure components.

## Project Structure

```text
company-research-agent/
|
├── app.py
├── graph.py
├── ARCHITECTURE.md
├── README.md
├── requirements.txt
├── .gitignore
|
├── application/
│   ├── __init__.py
│   ├── dtos.py
│   └── research_use_case.py
|
├── domain/
│   └── ports.py
|
├── models/
│   ├── __init__.py
│   └── research_state.py
|
├── infrastructure/
│   ├── __init__.py
│   ├── container.py
│   ├── aurai_llm.py
│   ├── exa_search.py
│   ├── firecrawl_scraper.py
│   ├── search_aggregator.py
│   ├── serp_search.py
│   |
│   └── tools/
│       ├── __init__.py
│       └── search_tools.py
|
├── presentation/
│   ├── __init__.py
│   ├── api.py
│   ├── mappers.py
│   └── schemas.py
|
└── tests/
```

## Architecture

The project follows a lightweight layered architecture.

### Presentation

The `presentation/` layer contains the HTTP/API boundary.

Main files:

- `presentation/api.py`
- `presentation/schemas.py`
- `presentation/mappers.py`

Responsibilities:

- Define API routes.
- Validate incoming HTTP requests.
- Map API schemas to application DTOs.
- Map application responses back to API responses.

### Application

The `application/` layer contains the application use case and DTOs.

Main files:

- `application/dtos.py`
- `application/research_use_case.py`

Responsibilities:

- Represent application-level input/output.
- Coordinate execution of the research graph.
- Keep the API layer separate from the workflow implementation.

### Domain

The `domain/` layer defines the contracts used by the application and infrastructure.

Main file:

- `domain/ports.py`

The domain does not depend on concrete external providers.

### Infrastructure

The `infrastructure/` layer contains concrete integrations with external services.

Main components:

- `serp_search.py` — SerpAPI search adapter.
- `exa_search.py` — Exa search adapter.
- `search_aggregator.py` — combines search providers.
- `firecrawl_scraper.py` — Firecrawl scraping adapter.
- `aurai_llm.py` — Aurai/OpenAI-compatible LLM adapter.
- `tools/search_tools.py` — LangChain tool used by the LangGraph researcher.
- `container.py` — creates the concrete infrastructure adapters used by the application.

### Graph

`graph.py` contains the LangGraph workflow.

The graph is responsible for orchestration rather than HTTP handling.

Current workflow:

```text
START
  |
  v
researcher
  |
  v
search_company tool
  |
  v
collect_tool_results
  |
  v
scrape
  |
  v
evaluator
  |
  +--------------------+
  |                    |
  | RESEARCH_MORE      | sufficient
  v                    v
researcher           report
                       |
                       v
                      END
```

The researcher decides whether another search is required.

The evaluator reviews the collected evidence and can recommend a focused query for the next research cycle.

The graph has a hard maximum of:

```text
MAX_RESEARCH_ITERATIONS = 3
```

This prevents uncontrolled research loops.

## LangGraph State

The graph state contains the information required throughout the research process.

Important fields include:

```text
company_name
company_domain
search_results
scraped_urls
scraped_content
research_context
report
messages
iteration
evaluation
evaluation_history
```

### Company Identity

The original company name and domain are preserved in graph state.

The researcher tool-call normalization ensures that search requests continue using the original company identity even when additional research is requested.

### Search Results

Search results collected during different research cycles are merged and deduplicated by URL.

### Scraped URLs

URLs that have already been scraped are tracked to prevent repeated scraping.

### Research Context

Search evidence and scraped content are combined into a compact research context.

The context is intentionally limited to prevent excessive LLM context size.

### Evaluation

The evaluator produces structured research feedback, including:

```text
decision
research_area
missing_information
recommended_query
reason
```

If the decision is:

```text
RESEARCH_MORE
```

and a valid recommended query exists, the graph starts another research cycle.

Otherwise, the graph proceeds to report generation.

## Search Strategy

The current search infrastructure combines:

- SerpAPI
- Exa

The search layer is designed so that multiple providers can contribute evidence without requiring changes to the application layer.

The LangGraph researcher uses the `search_company` tool.

The researcher is instructed to:

- Use one focused query per research iteration.
- Preserve the original company name.
- Preserve the original company domain.
- Follow the evaluator's recommended query when additional research is requested.
- Avoid repeatedly searching for information already available.
- Avoid inventing unsupported information.

## Scraping Strategy

Firecrawl is used to collect page content from selected search-result URLs.

The graph limits scraping by:

- Maximum number of URLs per scraping operation.
- Tracking URLs that were already scraped.
- Limiting the total research context size.

This prevents unnecessary repeated scraping and uncontrolled context growth.

## Research Areas

The researcher is designed to investigate areas such as:

1. Company overview.
2. Products and services.
3. Company size and scale.
4. Business domains and industries.
5. Latest news.
6. Hiring signals.
7. Funding and financial activity.
8. Technology and AI initiatives.
9. Business expansion.
10. Strategic priorities.
11. Potential business needs.

The evaluator identifies the most important missing information and can direct the next research cycle toward that area.

## Report Format

The final report is designed for B2B sales intelligence.

Typical sections include:

```text
# Company Overview

# Products & Services

# Company Size / Scale

# Industries / Business Domains

# Latest News

# Hiring Signals

# Funding / Financial Activity

# Technology / AI Initiatives

# Business Expansion

# Strategic Priorities

# Potential Need For Our Product

# Executive Summary

# Sources
```

The report should be based on the collected evidence.

The system is instructed not to invent unsupported facts.

When information cannot be supported by the collected evidence, the report should indicate that the information was not found rather than presenting an unsupported claim.

## Requirements

- Python 3.12+
- FastAPI
- Uvicorn
- LangChain
- LangGraph
- `langchain-openai`
- SerpAPI
- Exa
- Firecrawl
- Pydantic
- An OpenAI-compatible LLM endpoint

Install dependencies:

```bash
pip install -r requirements.txt
```

## Environment Variables

Create a `.env` file in the project root.

Example:

```env
OPENAI_BASE_URL=your_openai_compatible_base_url
OPENAI_API_KEY=your_llm_api_key
SERPAPI_API_KEY=your_serpapi_key
FIRECRAWL_API_KEY=your_firecrawl_key
EXA_API_KEY=your_exa_key
```

Never commit `.env` or API keys to GitHub.

## Run the API

### Windows PowerShell

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Start FastAPI:

```powershell
uvicorn app:app --reload
```

The API will be available at:

```text
http://127.0.0.1:8000
```

Swagger/OpenAPI documentation:

```text
http://127.0.0.1:8000/docs
```

## API

### Health Check

```http
GET /health
```

Example response:

```json
{
  "status": "ok",
  "service": "company-research-agent"
}
```

### Research Company

```http
POST /research
```

Request:

```json
{
  "company_name": "Microsoft",
  "company_domain": "microsoft.com"
}
```

Response:

```json
{
  "markdown": "# Company Overview\n..."
}
```

### Example with curl

```bash
curl -X POST "http://127.0.0.1:8000/research"   -H "Content-Type: application/json"   -d "{\"company_name\":\"Microsoft\",\"company_domain\":\"microsoft.com\"}"
```

## Testing

Run the complete test suite:

```bash
python -m pytest -v
```

Useful import checks:

```bash
python -c "from app import app; print('APP OK')"
```

```bash
python -c "from graph import research_graph; print('GRAPH OK')"
```

```bash
python -c "from presentation.api import router; print('API OK')"
```

### API Smoke Test

Start the server:

```powershell
uvicorn app:app --reload
```

Then check:

```text
GET http://127.0.0.1:8000/health
```

And test:

```text
POST http://127.0.0.1:8000/research
```

with:

```json
{
  "company_name": "Microsoft",
  "company_domain": "microsoft.com"
}
```

A successful request should return a Markdown research report.

## Validation

Before considering the project complete, verify:

```text
1. Tests pass.
2. FastAPI application imports successfully.
3. LangGraph graph imports successfully.
4. Presentation router imports successfully.
5. /health returns HTTP 200.
6. /research returns a Markdown report.
7. No stale imports reference agent.py.
8. No stale imports reference ResearchService.
9. No stale imports reference models.research.
10. Accidental untracked files are removed.
```

Useful stale-reference checks on Windows PowerShell:

```powershell
git grep -n "ResearchService" -- . ':!tree.txt'
```

```powershell
git grep -n "from agent" -- .
```

```powershell
git grep -n "import agent" -- .
```

```powershell
git grep -n "models.research" -- .
```

These commands should not report active source-code references to the removed architecture.

## Important Limitations

The current version is an MVP.

- Search quality depends on SerpAPI and Exa results.
- Firecrawl availability and rate limits can affect scraping.
- The amount of scraped content sent to the LLM is intentionally limited.
- Research quality depends on the evidence returned by search and scraping.
- The evaluator can only request additional research within the configured iteration limit.
- The final report quality depends on the LLM and the collected evidence.
- The system does not guarantee that every company fact can be discovered.

## Future Improvements

Possible future improvements include:

1. Add source relevance scoring before scraping.
2. Add retry and backoff handling for external services.
3. Scrape pages concurrently with controlled concurrency.
4. Improve specialized search strategies for hiring, funding, news, and technology signals.
5. Add structured source metadata and stronger citations.
6. Add persistent research history.
7. Add streaming responses.
8. Add Docker deployment.
9. Add CI/CD with GitHub Actions.
10. Add automated end-to-end LangGraph tests.
11. Add observability and tracing.
12. Add configurable research depth.

## Tech Stack

- Python
- FastAPI
- Pydantic
- LangChain
- LangGraph
- SerpAPI
- Exa
- Firecrawl
- Aurai / OpenAI-compatible API
- Uvicorn
- Pytest

## Status

**MVP completed and working locally.**

The project uses a layered architecture with FastAPI, application DTOs/use cases, infrastructure adapters, and a LangGraph-based iterative research workflow.

The research pipeline is intended to be validated through automated tests, application import checks, graph import checks, API smoke testing, and a successful company research request.
