"""
Log Analyzer - Graph Assembly
"""
from langgraph.graph import StateGraph, END
from .state import LogAnalyzerState
from .nodes import read_logfile, analyze_log, save_output, retrieve_context,load_memories

def build_graph():
    """Build and return compiled log analyzer graph with RAG."""

    workflow = StateGraph(LogAnalyzerState)

    # Add nodes
    workflow.add_node("read", read_logfile)
    workflow.add_node("load_memories", load_memories)  # NEW
    workflow.add_node("retrieve", retrieve_context)
    workflow.add_node("analyze", analyze_log)
    workflow.add_node("save", save_output)

    # Connect nodes
    workflow.set_entry_point("read")
    workflow.add_edge("read", "load_memories")              # NEW
    workflow.add_edge("load_memories", "retrieve")              # NEW
    workflow.add_edge("retrieve", "analyze")           # NEW
    workflow.add_edge("analyze", "save")
    workflow.add_edge("save", END)

    return workflow.compile()