from src.graph.test_case_rag_memory.graph import build_graph
from src.core import get_logger

logger = get_logger("🚀 Starting TestCase Generator pipeline (with Human Approval)...")


def main():
    app = build_graph()

    # Initialize empty state
    init_state = {
        "requirements": "",
        "retrieved_context":"",
        "conversation_history": [],  # Short term memory
        "past_patterns": "",  # Long
        "testcases": [],
        "errors": [],
        "validation_status": "",  # "Pass" | "Fail"
        "retry_count": 0,
        "human_approval": "pending",  # "pending" | "approved" | "rejected"
        "human_feedback": ""
    }

    final_state = app.invoke(init_state)

    # Show results
    logger.info(f"✅ Test Case Driver Pipeline complete!")
    logger.info(f"Generated {len(final_state.get('testcases', []))} test cases")
    logger.info(f"Validation: {final_state.get('validation_status', 'unknown')}")
    logger.info(f"Validation: {final_state.get('retry_count', 0)}")
    logger.info(f"Validation: {final_state.get('human_approval', 'unknown')}")


    if final_state.get('human_feedback'):
        logger.info(f"Human Feedback: {final_state['human_feedback']}")

    if final_state.get('errors'):
        logger.error(f"Errors: {final_state['errors']}")


if __name__ == "__main__":
    main()