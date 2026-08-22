# Company Research Agent Architecture

## Overview

The Company Research Agent is an AI-powered B2B research system that collects external evidence about a company and generates a structured sales intelligence report.

The system is built using:

- FastAPI for the HTTP API.
- Pydantic for API request and response validation.
- LangGraph for workflow orchestration.
- Aurai as the LLM provider through an OpenAI-compatible interface.
- SerpAPI and Exa as search providers.
- Firecrawl for website scraping.

The architecture separates:

- Presentation
- Application
- Domain
- Infrastructure
- Workflow orchestration
- State management

The project intentionally avoids unnecessary dependency-injection frameworks, factories, and excessive abstractions.

---

## Project Structure

```text
company-research-agent/
│
├── app.py
├── graph.py
├── ARCHITECTURE.md
├── README.md
│
├── application/
│   ├── __init__.py
│   ├── dtos.py
│   └── research_use_case.py
│
├── domain/
│   ├── __init__.py
│   └── ports.py
│
├── models/
│   ├── __init__.py
│   └── research_state.py
│
├── infrastructure/
│   ├── __init__.py
│   ├── container.py
│   ├── aurai_llm.py
│   ├── exa_search.py
│   ├── firecrawl_scraper.py
│   ├── search_aggregator.py
│   ├── serp_search.py
│   │
│   └── tools/
│       ├── __init__.py
│       └── search_tools.py
│
├── presentation/
│   ├── __init__.py
│   ├── api.py
│   ├── mappers.py
│   └── schemas.py
│
└── tests/