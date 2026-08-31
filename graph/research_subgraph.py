# =========================================================
# graph/research_subgraph.py
# =========================================================

"""
Deep Research Sub-Graph.

This is the original single-company research workflow
extracted into a self-contained sub-graph:

    researcher → tools → collect → scrape → evaluator → report

All node functions, routers, and helpers are preserved
from the original graph.py with no logic modifications.

The discovery (lookalike) agent runs after the report.
"""

import json
import logging

from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
)

from langgraph.graph import (
    StateGraph,
    START,
    END,
)

from langgraph.prebuilt import ToolNode

from infrastructure.container import (
    scraper_adapter,
    llm_adapter,
)

from infrastructure.tools.search_tools import (
    search_company,
)

from infrastructure.cache import research_cache

from graph.state import ResearchState


logger = logging.getLogger(__name__)


# =========================================================
# CONFIGURATION
# =========================================================

MAX_RESEARCH_ITERATIONS = 3

MAX_SCRAPE_URLS = 3

MAX_CONTENT_PER_URL = 8000

MAX_RESEARCH_CONTEXT = 24000


# =========================================================
# RESEARCHER SYSTEM PROMPT
# =========================================================

RESEARCHER_SYSTEM_PROMPT = """
You are an autonomous B2B company research agent.

Your job is to collect reliable external evidence about
a company before a final sales intelligence report is generated.

You have access to one tool:

search_company

IMPORTANT RESEARCH AREAS:

1. Company overview
2. Products and services
3. Company size / scale
4. Business domains / industries
5. Latest news
6. Hiring signals
7. Funding / financial activity
8. Technology and AI initiatives
9. Business expansion
10. Strategic priorities
11. Potential business needs

RESEARCH STRATEGY:

At the beginning of a research task, perform broad research.

After receiving research evidence and evaluator feedback,
focus your next search on the most important missing area.

If the evaluator recommends a research query, that query
is the PRIMARY research direction and must be used.

Do NOT replace or rewrite the evaluator's recommended query
when additional research is requested.

Do NOT repeatedly search for information already available.

Do NOT invent information.

Do NOT assume information that is not supported by evidence.

Use ONE focused search query per research iteration.

When the evidence is sufficient, do not call the search tool.

IMPORTANT TOOL PARAMETERS:

- Always use the original Company Name provided in the task.
- Always use the original Company Domain when one exists.
- When the evaluator provides a recommended query,
  use that exact query in the search_company tool.
- Do not omit the company domain when it is available.
"""


# =========================================================
# HELPERS
# =========================================================

def build_research_context(
    search_results: list[dict],
    scraped_content: str,
) -> str:
    """
    Build a compact research context for the LLM.

    The context contains:

    - Search evidence
    - Scraped website evidence

    It is always truncated to MAX_RESEARCH_CONTEXT.
    """

    search_evidence = []

    for result in search_results:

        if not isinstance(
            result,
            dict,
        ):
            continue

        search_evidence.append(
            {
                "title": result.get(
                    "title",
                    "",
                ),
                "url": result.get(
                    "url",
                    "",
                ),
                "snippet": result.get(
                    "snippet",
                    "",
                ),
                "source": result.get(
                    "source",
                    "",
                ),
            }
        )

    payload = {
        "search_results": search_evidence,
        "scraped_content": scraped_content,
    }

    return json.dumps(
        payload,
        ensure_ascii=False,
        indent=2,
    )[:MAX_RESEARCH_CONTEXT]


def build_researcher_messages(
    state: ResearchState,
) -> list:
    """
    Build a fresh researcher conversation.

    We rebuild the conversation from state instead of
    continuously appending messages.

    This prevents:

    - context explosion
    - duplicated messages
    - invalid tool-message sequences
    - malformed tool-call conversations
    """

    company_name = state[
        "company_name"
    ]

    company_domain = (
        state.get(
            "company_domain"
        )
        or "N/A"
    )

    research_context = (
        state.get(
            "research_context"
        )
        or "No research evidence has been collected yet."
    )

    evaluation = state.get(
        "evaluation",
        {},
    )

    evaluation_text = ""

    if evaluation:

        evaluation_text = (
            "\n\nLATEST RESEARCH EVALUATION\n"
            "===========================\n"
            f"Decision: "
            f"{evaluation.get('decision', '')}\n"
            f"Research area: "
            f"{evaluation.get('research_area', '')}\n"
            f"Missing information: "
            f"{evaluation.get('missing_information', [])}\n"
            f"Recommended query: "
            f"{evaluation.get('recommended_query', '')}\n"
            f"Reason: "
            f"{evaluation.get('reason', '')}\n"
            "===========================\n"
        )

    return [
        SystemMessage(
            content=RESEARCHER_SYSTEM_PROMPT
        ),
        HumanMessage(
            content=(
                f"Company Name: {company_name}\n"
                f"Company Domain: {company_domain}\n\n"
                "CURRENT RESEARCH EVIDENCE\n"
                "=========================\n\n"
                f"{research_context}\n"
                f"{evaluation_text}\n"
                "=========================\n\n"
                "Perform the next research action if necessary.\n\n"
                "IMPORTANT:\n"
                "- Preserve the original company name.\n"
                "- Preserve the original company domain.\n"
                "- If the evaluator provided a recommended query, "
                "use that exact query with search_company.\n"
                "- Use only ONE focused search query.\n"
                "- If no additional evidence is required, do not "
                "call the search tool."
            )
        ),
    ]


# =========================================================
# NORMALIZE RESEARCHER TOOL CALLS
# =========================================================

def normalize_research_tool_calls(
    response,
    state: ResearchState,
):
    """
    Normalize search_company arguments.

    Guarantees:

    - company_name comes from graph state
    - company_domain comes from graph state
    - evaluator query has priority
    """

    tool_calls = getattr(
        response,
        "tool_calls",
        None,
    )

    if not tool_calls:
        return response

    company_name = state[
        "company_name"
    ]

    company_domain = state.get(
        "company_domain"
    )

    evaluation = state.get(
        "evaluation",
        {},
    )

    recommended_query = (
        evaluation.get(
            "recommended_query",
            "",
        )
        if evaluation
        else ""
    )

    normalized_tool_calls = []

    for tool_call in tool_calls:

        if tool_call.get(
            "name"
        ) != "search_company":

            normalized_tool_calls.append(
                tool_call
            )

            continue

        args = dict(
            tool_call.get(
                "args",
                {},
            )
        )

        # -------------------------------------------------
        # Preserve company identity
        # -------------------------------------------------

        args["company_name"] = (
            company_name
        )

        args["company_domain"] = (
            company_domain
        )

        # -------------------------------------------------
        # Evaluator query has absolute priority
        # -------------------------------------------------

        if recommended_query:

            args["query"] = (
                recommended_query
            )

        normalized_tool_calls.append(
            {
                **tool_call,
                "args": args,
            }
        )

        logger.info(
            "Normalized search_company call: "
            "company=%s domain=%s query=%s",
            company_name,
            company_domain,
            args.get("query"),
        )

    return response.model_copy(
        update={
            "tool_calls": normalized_tool_calls
        }
    )


# =========================================================
# RESEARCHER NODE
# =========================================================

async def researcher_node(
    state: ResearchState,
):
    """
    Ask Aurai whether another search should be performed.

    IMPORTANT:

    The iteration counter represents the research cycle
    currently being executed.

    Therefore iteration 3 is still allowed to execute
    its search tool.

    The evaluator after iteration 3 will terminate the graph.
    """

    current_iteration = (
        state.get(
            "iteration",
            0,
        )
    )

    next_iteration = (
        current_iteration + 1
    )

    logger.info(
        "Research iteration %d/%d",
        next_iteration,
        MAX_RESEARCH_ITERATIONS,
    )

    messages = build_researcher_messages(
        state
    )

    response = await llm_adapter.decide_next_action(
        company_name=state[
            "company_name"
        ],
        company_domain=state.get(
            "company_domain"
        ),
        research_context=state.get(
            "research_context",
            "",
        ),
        messages=messages,
    )

    response = normalize_research_tool_calls(
        response=response,
        state=state,
    )

    tool_calls = getattr(
        response,
        "tool_calls",
        None,
    )

    if tool_calls:

        logger.info(
            "Aurai requested %d tool call(s)",
            len(tool_calls),
        )

    else:

        logger.info(
            "Aurai did not request additional research"
        )

    conversation = [
        *messages,
        response,
    ]

    return {
        "messages": conversation,
        "iteration": next_iteration,
    }


# =========================================================
# ROUTER AFTER RESEARCHER
# =========================================================

def route_after_researcher(
    state: ResearchState,
):
    """
    Decide whether to execute the research tool
    or finish with a report.

    The maximum research iteration limit
    always has priority.
    """

    iteration = state.get(
        "iteration",
        0,
    )

    # =====================================================
    # HARD STOP
    # =====================================================

    if iteration >= MAX_RESEARCH_ITERATIONS:

        logger.info(
            "Maximum research iterations reached "
            "(iteration=%d, max=%d). "
            "Routing directly to report.",
            iteration,
            MAX_RESEARCH_ITERATIONS,
        )

        return "report"

    # =====================================================
    # SAFETY CHECK
    # =====================================================

    messages = state.get(
        "messages",
        [],
    )

    if not messages:

        logger.warning(
            "No researcher messages found. "
            "Routing to report."
        )

        return "report"

    # =====================================================
    # CHECK LAST AI MESSAGE
    # =====================================================

    last_message = messages[-1]

    tool_calls = getattr(
        last_message,
        "tool_calls",
        None,
    )

    # =====================================================
    # TOOL REQUEST
    # =====================================================

    if tool_calls:

        logger.info(
            "Researcher requested %d tool call(s). "
            "Routing to tools.",
            len(tool_calls),
        )

        return "tools"

    # =====================================================
    # NO MORE RESEARCH
    # =====================================================

    logger.info(
        "Researcher did not request additional research. "
        "Routing to report."
    )

    return "report"


# =========================================================
# COLLECT TOOL RESULTS
# =========================================================

def collect_tool_results(
    state: ResearchState,
):
    """
    Extract search results from ToolMessage objects.

    Results are deduplicated by URL.
    """

    messages = state.get(
        "messages",
        [],
    )

    search_results = list(
        state.get(
            "search_results",
            [],
        )
    )

    existing_urls = {
        result.get("url")
        for result in search_results
        if isinstance(
            result,
            dict,
        )
        and result.get("url")
    }

    for message in messages:

        if message.__class__.__name__ != "ToolMessage":
            continue

        if getattr(
            message,
            "name",
            None,
        ) != "search_company":
            continue

        content = message.content

        if isinstance(
            content,
            str,
        ):

            try:

                content = json.loads(
                    content
                )

            except json.JSONDecodeError:

                logger.warning(
                    "Could not parse search tool result"
                )

                continue

        if not isinstance(
            content,
            list,
        ):
            continue

        for result in content:

            if not isinstance(
                result,
                dict,
            ):
                continue

            url = result.get(
                "url"
            )

            if not url:
                continue

            if url in existing_urls:
                continue

            search_results.append(
                result
            )

            existing_urls.add(
                url
            )

    logger.info(
        "Collected %d unique search results",
        len(search_results),
    )

    research_context = build_research_context(
        search_results=search_results,
        scraped_content=state.get(
            "scraped_content",
            "",
        ),
    )

    return {
        "search_results": search_results,
        "research_context": research_context,
    }


# =========================================================
# SCRAPE NODE
# =========================================================

def scrape_node(
    state: ResearchState,
):
    """
    Scrape only URLs that have never been scraped.

    This prevents repeated Firecrawl calls across
    research iterations.
    """

    all_results = state.get(
        "search_results",
        [],
    )

    scraped_urls = set(
        state.get(
            "scraped_urls",
            [],
        )
    )

    urls_to_scrape = []

    for result in all_results:

        if not isinstance(
            result,
            dict,
        ):
            continue

        url = result.get(
            "url"
        )

        if not url:
            continue

        if url in scraped_urls:
            continue

        urls_to_scrape.append(
            url
        )

        if len(
            urls_to_scrape
        ) >= MAX_SCRAPE_URLS:

            break

    if not urls_to_scrape:

        logger.info(
            "No new URLs available for scraping"
        )

        research_context = build_research_context(
            search_results=all_results,
            scraped_content=state.get(
                "scraped_content",
                "",
            ),
        )

        return {
            "research_context": research_context
        }

    logger.info(
        "Scraping %d new URLs",
        len(urls_to_scrape),
    )

    content = scraper_adapter.scrape(
        urls_to_scrape
    )

    logger.info(
        "Scraping returned %d characters",
        len(content),
    )

    previous_content = state.get(
        "scraped_content",
        "",
    )

    if previous_content:

        combined_content = (
            previous_content
            + "\n\n"
            + content
        )

    else:

        combined_content = content

    # Keep the newest research context within limits.
    combined_content = combined_content[
        -MAX_RESEARCH_CONTEXT:
    ]

    scraped_urls.update(
        urls_to_scrape
    )

    research_context = build_research_context(
        search_results=all_results,
        scraped_content=combined_content,
    )

    return {
        "scraped_urls": list(
            scraped_urls
        ),
        "scraped_content": combined_content,
        "research_context": research_context,
    }


# =========================================================
# EVALUATOR NODE
# =========================================================

async def evaluator_node(
    state: ResearchState,
):
    """
    Evaluate the collected evidence.

    The evaluator:

    - does not search
    - identifies missing information
    - selects the most important research area
    - recommends one focused query
    """

    logger.info(
        "Evaluating research completeness"
    )

    research_context = state.get(
        "research_context",
        "",
    )

    evaluation_history = list(
        state.get(
            "evaluation_history",
            [],
        )
    )

    evaluation = await llm_adapter.evaluate_research(
        company_name=state[
            "company_name"
        ],
        company_domain=state.get(
            "company_domain"
        ),
        research_context=research_context,
        evaluation_history=evaluation_history,
    )

    logger.info(
        "Evaluation completed: decision=%s area=%s",
        evaluation.get(
            "decision"
        ),
        evaluation.get(
            "research_area"
        ),
    )

    logger.info(
        "Missing information: %s",
        evaluation.get(
            "missing_information",
            [],
        ),
    )

    logger.info(
        "Recommended query: %s",
        evaluation.get(
            "recommended_query",
            "",
        ),
    )

    evaluation_history.append(
        evaluation
    )

    return {
        "evaluation": evaluation,
        "evaluation_history": evaluation_history,
    }


# =========================================================
# ROUTER AFTER EVALUATOR
# =========================================================

def route_after_evaluator(
    state: ResearchState,
):
    """
    Decide whether another research cycle is required.

    MAX_RESEARCH_ITERATIONS is checked HERE, after the
    current search/scrape/evaluation cycle has completed.
    """

    iteration = state.get(
        "iteration",
        0,
    )

    evaluation = state.get(
        "evaluation",
        {},
    )

    decision = evaluation.get(
        "decision"
    )

    # -----------------------------------------------------
    # Hard stop after a COMPLETE research cycle.
    # -----------------------------------------------------

    if iteration >= MAX_RESEARCH_ITERATIONS:

        logger.info(
            "Maximum research iterations reached "
            "after completed research cycle"
        )

        return "report"

    # -----------------------------------------------------
    # Evaluator wants more research.
    # -----------------------------------------------------

    if decision == "RESEARCH_MORE":

        query = (
            evaluation.get(
                "recommended_query",
                "",
            )
            or ""
        ).strip()

        if query:

            logger.info(
                "Evaluator requested additional research: %s",
                query,
            )

            return "researcher"

        logger.warning(
            "Evaluator requested more research "
            "without a valid query. "
            "Generating report instead."
        )

        return "report"

    # -----------------------------------------------------
    # Evidence is sufficient.
    # -----------------------------------------------------

    logger.info(
        "Evaluator considers research sufficient"
    )

    return "report"


# =========================================================
# FINAL REPORT NODE
# =========================================================

async def report_node(
    state: ResearchState,
):
    """
    Generate the final sales intelligence report.
    """

    logger.info(
        "Generating final report"
    )

    content = state.get(
        "research_context",
        "",
    )

    if not content:

        content = state.get(
            "scraped_content",
            "",
        )

    report = await llm_adapter.generate_report(
        company_name=state[
            "company_name"
        ],
        company_domain=state.get(
            "company_domain"
        ),
        content=content,
    )

    logger.info(
        "Final report generated"
    )

    return {
        "report": report,
    }


# =========================================================
# DISCOVERY / LOOKALIKE NODE
# =========================================================

async def discovery_node(
    state: ResearchState,
):
    """
    Generate lookalike company suggestions based
    on the completed research report.

    Output-only: lookalikes are NOT fed back into
    the pipeline.
    """

    report = state.get(
        "report",
        "",
    )

    if not report:

        logger.warning(
            "No report available for discovery"
        )

        return {
            "lookalikes": [],
        }

    company_name = state[
        "company_name"
    ]

    company_domain = state.get(
        "company_domain"
    )

    logger.info(
        "Running discovery agent for %s",
        company_name,
    )

    try:

        lookalikes = await llm_adapter.discover_lookalikes(
            company_name=company_name,
            company_domain=company_domain,
            report=report,
        )

    except Exception:

        logger.exception(
            "Discovery agent failed for %s",
            company_name,
        )

        lookalikes = []

    # -------------------------------------------------
    # Cache the completed report + lookalikes
    # -------------------------------------------------

    research_cache.put(
        company_name=company_name,
        company_domain=company_domain,
        report=report,
        lookalikes=lookalikes,
    )

    return {
        "lookalikes": lookalikes,
    }


# =========================================================
# BUILD SUB-GRAPH
# =========================================================

def build_research_subgraph() -> StateGraph:
    """
    Build and compile the deep research sub-graph.

    Flow:
        researcher → tools → collect → scrape
            → evaluator → (loop or report)
            → discovery → END
    """

    builder = StateGraph(ResearchState)

    # -------------------------------------------------
    # NODES
    # -------------------------------------------------

    builder.add_node(
        "researcher",
        researcher_node,
    )

    builder.add_node(
        "tools",
        ToolNode(
            [search_company]
        ),
    )

    builder.add_node(
        "collect_tool_results",
        collect_tool_results,
    )

    builder.add_node(
        "scrape",
        scrape_node,
    )

    builder.add_node(
        "evaluator",
        evaluator_node,
    )

    builder.add_node(
        "report",
        report_node,
    )

    builder.add_node(
        "discovery",
        discovery_node,
    )

    # -------------------------------------------------
    # EDGES
    # -------------------------------------------------

    builder.add_edge(
        START,
        "researcher",
    )

    builder.add_conditional_edges(
        "researcher",
        route_after_researcher,
        {
            "tools": "tools",
            "report": "report",
        },
    )

    builder.add_edge(
        "tools",
        "collect_tool_results",
    )

    builder.add_edge(
        "collect_tool_results",
        "scrape",
    )

    builder.add_edge(
        "scrape",
        "evaluator",
    )

    builder.add_conditional_edges(
        "evaluator",
        route_after_evaluator,
        {
            "researcher": "researcher",
            "report": "report",
        },
    )

    builder.add_edge(
        "report",
        "discovery",
    )

    builder.add_edge(
        "discovery",
        END,
    )

    return builder.compile()


# =========================================================
# COMPILED SUB-GRAPH
# =========================================================

research_subgraph = build_research_subgraph()
