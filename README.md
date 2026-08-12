# Company Research Sales Agent

An AI-powered B2B company research agent that takes a company name/domain, searches the web using multiple providers, scrapes relevant pages, and generates a structured Markdown sales-research report.

## Overview

The agent is designed for sales research and lead qualification.

### Pipeline

```text
Company Name + Domain
        |
        v
  SerpAPI + Exa
        |
        v
 Search Aggregator
        |
        v
 Unique Search Results
        |
        v
   Top URLs
        |
        v
    Firecrawl
        |
        v
  Scraped Content
        |
        v
    Aurai LLM
        |
        v
 Markdown Research Report
```

The workflow is orchestrated with LangGraph:

```text
START
  |
  v
Search Node
  |
  v
Scrape Node
  |
  v
Report Node
  |
  v
 END
```

## Features

- Multi-provider web search with SerpAPI and Exa.
- Duplicate URL removal through `SearchAggregator`.
- Web-page scraping with Firecrawl.
- LLM report generation through an OpenAI-compatible Aurai endpoint.
- LangGraph workflow orchestration.
- FastAPI REST API.
- Pydantic request/response validation.
- Health-check endpoint.
- Clear separation between domain, application, and infrastructure layers.
- Basic adapter tests for the external services.

## Project Structure

```text
company-research-agent/
|
├── application/
│   └── research_service.py
│
├── domain/
│   └── ports.py
│
├── infrastructure/
│   ├── aurai_llm.py
│   ├── exa_search.py
│   ├── firecrawl_scraper.py
│   ├── search_aggregator.py
│   └── serp_search.py
│
├── models/
│   └── research.py
│
├── agent.py
├── app.py
├── graph.py
├── config.py
├── prompts.py
├── requirements.txt
├── .gitignore
└── tests_*.py
```

### Architecture

The project follows a lightweight layered/adapter architecture:

- **Domain**: Defines ports/interfaces used by the application.
- **Application**: Contains the company-research business workflow.
- **Infrastructure**: Implements external integrations such as search, scraping, and the LLM.
- **Models**: Defines API request/response models.
- **Graph**: Defines the LangGraph orchestration.
- **Agent**: Composition root that connects infrastructure adapters to the application service.
- **FastAPI app**: Exposes the research workflow through HTTP.

The project intentionally avoids unnecessary factories, dependency-injection frameworks, and excessive abstractions.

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

Activate the virtual environment:

### Windows PowerShell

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
curl -X POST "http://127.0.0.1:8000/research" \
  -H "Content-Type: application/json" \
  -d "{\"company_name\":\"Microsoft\",\"company_domain\":\"microsoft.com\"}"
```

## LangGraph Workflow

The graph state contains:

```text
company_name
company_domain
search_results
scraped_content
report
```

### Search Node

Calls the configured search aggregator and stores the search results.

### Scrape Node

Extracts URLs from the search results, limits the number of pages scraped, and collects Markdown content from Firecrawl.

### Report Node

Sends the collected content to the LLM and stores the final Markdown report.

## Search Strategy

The current search layer combines:

- SerpAPI
- Exa

The `SearchAggregator`:

1. Calls each provider.
2. Collects their results.
3. Removes duplicate URLs.
4. Returns the configured maximum number of results.

This allows the system to benefit from more than one search provider without changing the application layer.

## Report Format

The generated report is designed for B2B sales research and contains:

```text
# Company Overview
# Products & Services
# Latest News
# Hiring Signals
# Funding
# Potential Need For Our Product
# Executive Summary
# Sources
```

The prompt instructs the model to avoid inventing information and to return `Information not found.` when the supplied content does not support a section.

## Testing

Run the research-service integration test:

```bash
python test_research_service.py
```

Useful adapter tests include:

```bash
python test_aurai_adapter.py
python test_exa_adapter.py
python test_firecrawl_adapter.py
python test_serpapi_adapter.py
```

Basic import checks:

```bash
python -c "from app import app; print('APP OK')"
python -c "from graph import research_graph; print('LANGGRAPH GRAPH OK')"
```

## Important Limitations

The current version is an MVP.

- Search quality depends on SerpAPI and Exa results.
- Firecrawl rate limits can affect scraping.
- The amount of scraped content sent to the LLM is intentionally limited.
- Report quality depends on the information returned by search and scraping.
- The agent does not claim facts that are absent from the collected content.

## Future Improvements

Possible next improvements:

1. Add source relevance scoring before scraping.
2. Add retry/backoff for Firecrawl rate limits.
3. Scrape pages concurrently with controlled concurrency.
4. Improve query generation for hiring, funding, news, and product signals.
5. Add structured source metadata and citations.
6. Add persistent research history.
7. Add streaming responses.
8. Add Docker deployment.
9. Add CI/CD with GitHub Actions.
10. Add automated tests for the complete LangGraph workflow.

## Tech Stack

- Python
- FastAPI
- LangChain
- LangGraph
- SerpAPI
- Exa
- Firecrawl
- Aurai / OpenAI-compatible API
- Pydantic
- Uvicorn

## Status

**MVP completed and working locally.**

The project has been tested through the FastAPI endpoint and the LangGraph workflow, and the source code is version-controlled with Git.
