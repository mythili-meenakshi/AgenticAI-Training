from langgraph.graph import StateGraph, END
from src.graph.test_case_generator.state import TestCaseState
from src.graph.test_case_rag_memory.nodes import (save_output,generate_tests,read_requirements,retrieve_context,
                                                 route_after_validation,
                                                 retry_generate,validate_tests,
                                                 show_preview,human_approval,route_after_human_approval,load_memories)

def build_graph():
    workflow = StateGraph(TestCaseState)

    #Add all functions from node into this section
    workflow.add_node("read",read_requirements)
    workflow.add_node("load_memory", load_memories)  # NEW
    workflow.add_node("retrieve", retrieve_context)
    workflow.add_node("generate",generate_tests )
    workflow.add_node("validate", validate_tests)
    workflow.add_node("retry", retry_generate)
    workflow.add_node("preview", show_preview)
    workflow.add_node("human_approval", human_approval)
    workflow.add_node("save", save_output)

    #Linear Edges
    workflow.set_entry_point("read")
    workflow.add_edge("read", "load_memory")
    workflow.add_edge("load_memory", "retrieve")
    workflow.add_edge("retrieve", "generate")
    workflow.add_edge("generate", "validate")

    # Conditional edge: validate → preview or retry
    workflow.add_conditional_edges(
        "validate",
        route_after_validation,
        {"preview":"preview" ,
         "retry":"retry"})

    # Preview → Human Approval (always)
    workflow.add_edge("preview","human_approval")


    # Conditional edge: human_approval → save or retry
    workflow.add_conditional_edges(
        "human_approval",
        route_after_human_approval,
        {"save":"save" ,
         "retry":"retry"})

    #from retry route back to validate
    workflow.add_edge("retry", "validate")

    workflow.add_edge("save", END)

    return workflow.compile()