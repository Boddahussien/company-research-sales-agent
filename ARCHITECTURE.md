# Architecture

## High-Level Architecture

```text
                    +----------------------+
                    |       FastAPI        |
                    |      POST /research  |
                    +----------+-----------+
                               |
                               v
                    +----------------------+
                    |    LangGraph Graph   |
                    +----------+-----------+
                               |
              +----------------+----------------+
              |                                 |
              v                                 v
        +-----------+                     +------------+
        | Search    |                     | Scrape     |
        | Node      |-------------------->| Node       |
        +-----+-----+                     +------+-----+
              |                                  |
              v                                  v
    +-------------------+               +----------------+
    | SearchAggregator  |               | Firecrawl      |
    +---------+---------+               +-------+--------+
              |                                 |
       +------+-------+                         |
       |              |                         |
       v              v                         v
    SerpAPI          Exa                  Scraped Markdown
       |              |                         |
       +------+-------+                         |
              |                                 |
              +----------------+----------------+
                               |
                               v
                       +---------------+
                       |  Report Node   |
                       +-------+-------+
                               |
                               v
                         Aurai LLM
                               |
                               v
                       Markdown Report
```

## Layers

### Domain

`domain/ports.py`

Defines the contracts expected by the application:

- Search
- Scraping
- LLM report generation

The domain does not depend on concrete external providers.

### Application

`application/research_service.py`

Coordinates the research process:

1. Search.
2. Extract URLs.
3. Scrape.
4. Limit content.
5. Generate report.

### Infrastructure

Concrete implementations live here:

- `serp_search.py`
- `exa_search.py`
- `search_aggregator.py`
- `firecrawl_scraper.py`
- `aurai_llm.py`

### Graph

`graph.py`

LangGraph turns the workflow into explicit nodes and edges:

```text
START -> search -> scrape -> report -> END
```

This gives the project a foundation for adding branching, retries, validation, or additional research steps later.

### Composition Root

`agent.py`

Creates the concrete adapters and connects them to `ResearchService`.

### API

`app.py`

Exposes the application through FastAPI and validates requests using Pydantic models.

## Data Flow

```text
ResearchRequest
      |
      v
LangGraph State
      |
      +--> search_results
      |
      +--> scraped_content
      |
      +--> report
      |
      v
ResearchResponse
```
