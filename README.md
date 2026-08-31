# Enterprise Company Research Agent

An AI-powered B2B sales intelligence and company research system. Upgraded to an enterprise-grade Multi-Agent architecture using LangGraph, this system handles concurrent batch processing, intelligent ICP (Ideal Customer Profile) filtering, and lookalike company discovery.

## Architecture Highlights

The system uses a Supervisor/Sub-graph architecture to efficiently process large datasets while managing API rate limits.

* **Caching Layer:** In-memory TTL cache deduplicates requests by normalized company identity, bypassing the graph for existing reports to save API credits and time.
* **Batch Filter Agent:** Evaluates batches of companies against a target ICP using lightweight LLM calls, reducing massive lists to only highly relevant prospects.
* **Concurrent Deep Research (Map-Reduce):** Utilizes LangGraph's `Send` API to fan-out and execute the deep research sub-graph asynchronously across multiple companies.
* **Discovery Agent:** Analyzes completed reports to generate lookalike company suggestions based on business intent and market positioning.
* **Asynchronous Orchestration:** FastAPI BackgroundTasks handle long-running batches, returning a `task_id` for status polling to prevent HTTP timeouts.

## Core Workflow

1. **API Initiation:** User submits a batch of companies via `POST /research/batch`.
2. **Deduplication:** System checks the cache; hits are instantly aggregated.
3. **ICP Filtering:** Cache misses are chunked and filtered concurrently by the LLM-driven Filter Agent.
4. **Fan-Out Research:** Relevant companies are fanned out to the Research Sub-Graph (Researcher -> Tools -> Scrape -> Evaluator -> Report -> Discovery).
5. **Reduction:** Results are dynamically merged and returned via polling `GET /research/batch/{task_id}`.

## Tech Stack

* **Orchestration:** LangGraph, LangChain
* **API Framework:** FastAPI, Uvicorn, Pydantic
* **LLM:** Aurai-3.0 (OpenAI-compatible API)
* **Search & Scraping:** SerpAPI, Exa, Firecrawl
* **Testing:** Pytest, AnyIO

## API Endpoints

* `GET /health` - Service health check.
* `POST /research` - Synchronous deep research for a single company.
* `POST /research/batch` - Asynchronous batch submission (returns `task_id`).
* `GET /research/batch/{task_id}` - Poll task status and retrieve aggregated Markdown reports and lookalikes.

## Environment Variables

Create a `.env` file in the project root:

```env
OPENAI_BASE_URL=your_openai_compatible_base_url
OPENAI_API_KEY=your_llm_api_key
SERPAPI_API_KEY=your_serpapi_key
FIRECRAWL_API_KEY=your_firecrawl_key
EXA_API_KEY=your_exa_key

# Optional Configurations
FILTER_BATCH_SIZE=10
FILTER_CONCURRENCY=5
CACHE_TTL_HOURS=24