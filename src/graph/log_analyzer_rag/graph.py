from langgraph.graph import StateGraph,END
from src.graph.log_analyzer.nodes import read_logfile,analyze_log,save_output
from src.graph.log_analyzer.state import LogAnalyzerState

def build_graph():
    workflow = StateGraph(LogAnalyzerState)

    workflow.add_node("read",read_logfile)
    workflow.add_node("analyze",analyze_log)
    workflow.add_node("save_output",save_output)

    workflow.set_entry_point("read")
    workflow.add_edge("read", "analyze")
    workflow.add_edge("analyze", "save_output")
    workflow.add_edge("save_output", END)

    return workflow.compile()

