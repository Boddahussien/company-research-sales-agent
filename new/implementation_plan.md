# Enterprise Multi-Agent System — Implementation Plan

Upgrade the Company Research Agent from a single-agent iterative workflow into a multi-agent system with batch processing, caching, concurrency, and discovery capabilities.

## Architecture Overview

```mermaid
graph TB
    API["FastAPI\n/research/batch"]
    CACHE["Deduplication &\nCache Check"]
    FILTER["Batch Filter Agent\n(ICP Scoring)"]
    FANOUT["Send API\nFan-Out"]
    
    subgraph "Deep Research Sub-Graph (per company)"
        R["Researcher"]
        T["Tools"]
        C["Collect Results"]
        S["Scrape"]
        E["Evaluator"]
        RPT["Report"]
    end
    
    DISCO["Discovery /\nLookalike Agent"]
    REDUCE["Reduce &\nAggregate"]
    
    API --> CACHE
    CACHE -->|"cache miss"| FILTER
    CACHE -->|"cache hit"| REDUCE
    FILTER --> FANOUT
    FANOUT --> R
    R --> T --> C --> S --> E
    E -->|"RESEARCH_MORE"| R
    E -->|"SUFFICIENT"| RPT
    RPT --> DISCO
    DISCO --> REDUCE
    REDUCE --> API
```

---

## Proposed Changes

### Component 1 — Cache Layer (New)

#### [NEW] [cache.py](file:///d:/projects/company-research-agent/infrastructure/cache.py)

An in-memory TTL cache (`dict[str, CacheEntry]`) keyed by normalized `company_name + domain`. Stores the final report markdown and a timestamp. TTL defaults to 24 hours (configurable via env `CACHE_TTL_HOURS`).

- `normalize_key(name, domain) → str` — lowercased, stripped key.
- `get(name, domain) → str | None` — returns cached report or None.
- `put(name, domain, report)` — stores report with timestamp.

This is a simple in-memory dict — no Redis dependency. For production scaling, a note will be left for swapping in Redis.

---

### Component 2 — Graph Restructuring

#### [DELETE] [graph.py](file:///d:/projects/company-research-agent/graph.py)

The monolithic `graph.py` will be replaced by a `graph/` package with clean separation.

#### [NEW] [graph/\_\_init\_\_.py](file:///d:/projects/company-research-agent/graph/__init__.py)

Re-exports `orchestrator_graph` (the main compiled graph) and `research_subgraph` (the per-company deep research sub-graph) for backwards compatibility.

#### [NEW] [graph/state.py](file:///d:/projects/company-research-agent/graph/state.py)

All state definitions:

- **`ResearchState`** — existing per-company state (unchanged fields, moved from `graph.py`).
- **`CompanyInput`** — lightweight `TypedDict` for `{ company_name, company_domain }`.
- **`OrchestratorState`** — top-level batch state:
  - `companies: list[CompanyInput]` — raw input list.
  - `icp_description: str` — the Ideal Customer Profile text.
  - `filtered_companies: list[CompanyInput]` — post-filter list.
  - `results: list[dict]` — aggregated `{ company_name, company_domain, report, lookalikes }` per company.
  - `cached_results: list[dict]` — results returned from cache (bypass graph).

#### [NEW] [graph/research_subgraph.py](file:///d:/projects/company-research-agent/graph/research_subgraph.py)

Extracts the existing deep-research loop (researcher → tools → collect → scrape → evaluator → report) into a self-contained `StateGraph(ResearchState)` compiled as `research_subgraph`. All existing node functions, routers, and helpers are moved here **unchanged** — no logic modifications.

#### [NEW] [graph/filter_agent.py](file:///d:/projects/company-research-agent/graph/filter_agent.py)

**Batch Filter Agent** node:

1. Receives `OrchestratorState` with `companies` (up to 7,000) and `icp_description`.
2. Chunks the list into batches of 10.
3. For each batch, sends a single LLM call asking: *"Given this ICP, which of these 10 companies are relevant? Return only the relevant ones."*
4. Uses `asyncio.gather` with a configurable concurrency semaphore (`FILTER_CONCURRENCY`, default 5) to parallelize batches.
5. Writes `filtered_companies` back to state.

> [!IMPORTANT]
> This agent uses **LLM-only** — no search or scrape tools. 7,000 companies ÷ 10 per batch = 700 LLM calls.

#### [NEW] [graph/discovery_agent.py](file:///d:/projects/company-research-agent/graph/discovery_agent.py)

**Discovery / Lookalike Agent** node:

1. Takes a completed company report from `ResearchState`.
2. Sends one LLM call asking: *"Based on this company's profile, suggest 5-10 lookalike companies (name + domain) that match similar business intent."*
3. Returns a `lookalikes: list[dict]` field (each with `company_name`, `company_domain`, `reason`).
4. These lookalikes are appended to the result but **not automatically fed back** into the pipeline (to avoid runaway costs). A `feed_back_lookalikes` flag can enable this.

#### [NEW] [graph/orchestrator.py](file:///d:/projects/company-research-agent/graph/orchestrator.py)

**Main Orchestrator Graph** — `StateGraph(OrchestratorState)`:

```
START
  → cache_check_node      # separates hits from misses
  → filter_agent_node     # ICP batch filtering (if > threshold)
  → fan_out_node          # uses Send() API for concurrent deep research
  → [research_subgraph]   # runs per-company (concurrent via Send)
  → reduce_node           # aggregates all results + cached results
  → END
```

The `fan_out_node` uses LangGraph's `Send("deep_research", company_input)` to launch concurrent sub-graph executions. Each `Send` payload includes the `company_name` and `company_domain`.

The `reduce_node` merges the results from all concurrent sub-graph runs with the cached results into the final `results` list.

> [!NOTE]
> The single-company `/research` endpoint continues to work by wrapping one company into the batch path.

---

### Component 3 — Domain Ports (Extension)

#### [MODIFY] [ports.py](file:///d:/projects/company-research-agent/domain/ports.py)

Add two new methods to `LLMPort`:

```python
async def filter_companies_batch(
    self,
    companies: list[dict],
    icp_description: str,
) -> list[dict]:
    """Filter a batch of companies against an ICP."""

async def discover_lookalikes(
    self,
    company_name: str,
    company_domain: str | None,
    report: str,
) -> list[dict]:
    """Generate lookalike company suggestions."""
```

#### [MODIFY] [aurai_llm.py](file:///d:/projects/company-research-agent/infrastructure/aurai_llm.py)

Implement the two new `LLMPort` methods in `AuraiLLMAdapter`.

---

### Component 4 — Application Layer

#### [MODIFY] [dtos.py](file:///d:/projects/company-research-agent/application/dtos.py)

Add new DTOs:

```python
class CompanyInputDTO(BaseModel):
    company_name: str
    company_domain: str | None = None

class BatchResearchRequestDTO(BaseModel):
    companies: list[CompanyInputDTO]
    icp_description: str = ""

class CompanyResultDTO(BaseModel):
    company_name: str
    company_domain: str | None
    report: str
    lookalikes: list[dict] = []
    from_cache: bool = False

class BatchResearchResponseDTO(BaseModel):
    task_id: str
    status: str  # "pending" | "running" | "completed" | "failed"
    total: int
    completed: int = 0
    results: list[CompanyResultDTO] = []
```

#### [MODIFY] [research_use_case.py](file:///d:/projects/company-research-agent/application/research_use_case.py)

- Keep the existing `execute()` for single-company (now routes through the cache + sub-graph).
- Add `execute_batch(request: BatchResearchRequestDTO) -> str` that:
  1. Generates a `task_id` (UUID).
  2. Stores the task in an in-memory task store.
  3. Launches the orchestrator graph in a `BackgroundTask`.
  4. Returns the `task_id` immediately.
- Add `get_task_status(task_id: str) -> BatchResearchResponseDTO` for polling.

---

### Component 5 — Presentation Layer

#### [MODIFY] [schemas.py](file:///d:/projects/company-research-agent/presentation/schemas.py)

Add schemas mirroring the new DTOs:

```python
class CompanyInputSchema(BaseModel):
    company_name: str
    company_domain: str | None = None

class BatchResearchRequestSchema(BaseModel):
    companies: list[CompanyInputSchema]
    icp_description: str = ""

class TaskStatusResponseSchema(BaseModel):
    task_id: str
    status: str
    total: int
    completed: int
    results: list[dict]
```

#### [MODIFY] [api.py](file:///d:/projects/company-research-agent/presentation/api.py)

Add two new endpoints:

- `POST /research/batch` — accepts `BatchResearchRequestSchema`, returns `{ task_id, status: "pending" }` immediately.
- `GET /research/batch/{task_id}` — returns the current task status with partial/complete results.

The existing `POST /research` endpoint remains **unchanged** for single-company use.

#### [MODIFY] [mappers.py](file:///d:/projects/company-research-agent/presentation/mappers.py)

Add mapper functions for the new batch schemas ↔ DTOs.

---

### Component 6 — Prompts

#### [MODIFY] [prompts.py](file:///d:/projects/company-research-agent/prompts.py)

Add two new prompt templates:

- **`ICP_FILTER_SYSTEM_PROMPT`** + **`ICP_FILTER_USER_PROMPT`** — for the batch filter agent. Instructs the LLM to evaluate 10 companies against an ICP and return only matching ones as JSON.
- **`DISCOVERY_SYSTEM_PROMPT`** + **`DISCOVERY_USER_PROMPT`** — for the lookalike agent. Instructs the LLM to suggest similar companies based on a completed report.

---

## Open Questions

> [!IMPORTANT]
> **ICP Description Source**: The `icp_description` will be a free-text field in the batch request. Should we also support a structured ICP format (industry, size, tech stack, etc.), or is free-text sufficient for now?

> [!IMPORTANT]
> **Lookalike Feed-Back**: The Discovery Agent can optionally feed its lookalike results back into the pipeline for automatic deep research. This is **disabled by default** to prevent runaway API costs. Should I implement the toggle for this, or leave it as output-only for now?

> [!IMPORTANT]
> **Filter Bypass Threshold**: For small batches (e.g., < 20 companies), should we skip the filter agent entirely and research all of them? I plan to default to skipping the filter when the batch size is ≤ 10.

> [!IMPORTANT]
> **Existing `graph.py` Migration**: The current `graph.py` (1155 lines) will be deleted and its content split into `graph/research_subgraph.py` (node logic) and `graph/state.py` (state definitions). The compiled graph will still be importable as `from graph import research_graph` via `graph/__init__.py`. The import in `research_use_case.py` will continue to work. **Is this acceptable, or do you want to keep the monolithic file?**

---

## Verification Plan

### Automated Tests

```bash
# Run existing tests to ensure no regressions
python -m pytest tests/ -v

# Run the server and test endpoints
uvicorn app:app --reload
```

### Manual Verification

1. **Single company** — `POST /research` with one company → verify report returns (existing behavior preserved).
2. **Single company cache hit** — repeat the same request → verify instant response from cache.
3. **Batch submission** — `POST /research/batch` with 25 companies + ICP → verify `task_id` returns immediately.
4. **Batch polling** — `GET /research/batch/{task_id}` → verify status transitions (`pending` → `running` → `completed`) and incremental `completed` count.
5. **Filter agent** — verify that a batch of 25 companies gets filtered down based on ICP relevance.
6. **Concurrent execution** — observe logs showing multiple sub-graph runs executing in parallel.
7. **Discovery agent** — verify lookalike suggestions appear in the final results.
