from src.graph.log_analyzer.graph import build_graph
from src.core import get_logger

logger = get_logger(" Log Analyzer - LangGraph Agent")


def main():
    app = build_graph()

    # Initialize empty state
    init_state = {
        "log_content": "",
        "analysis_text": "",
        "analysis_json": {},
        "executive_summary": "",
        "errors": []
    }

    final_state = app.invoke(init_state)

    # Show results
    logger.info(f"✅Log Analyzer Driver Pipeline complete!")
    if final_state.get('errors'):
        logger.error(f"Errors: {final_state['errors']}")
    else:
        logger.info("Generated 3 reports: text, JSON, executive summary")


if __name__ == "__main__":
    main()