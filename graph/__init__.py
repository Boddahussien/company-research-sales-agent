# =========================================================
# graph/__init__.py
# =========================================================

"""
Multi-Agent Research Graph Package.

Re-exports the compiled graphs for backwards compatibility:

    from graph import research_graph       # single-company
    from graph import orchestrator_graph   # batch pipeline
"""

from graph.research_subgraph import (
    research_subgraph,
)

from graph.orchestrator import (
    orchestrator_graph,
)

# Backwards compatibility alias.
# The original graph.py exported `research_graph`.
research_graph = research_subgraph

__all__ = [
    "research_graph",
    "research_subgraph",
    "orchestrator_graph",
]
