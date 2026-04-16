from langchain_core.output_parsers import StrOutputParser
from src.core import  get_logger,get_langchain_llm
from src.prompts import LOG_ANALYZER_PROMPT

logger = get_logger("log_analyzer_multi_agent - step 1")

# Initialize LLM and chain
llm = get_langchain_llm()
parser = StrOutputParser()
chain = llm | parser

def log_analyzer(state):
    """Analyze error logs and identify critical issues."""
    logger.info("🔍 Log Analyzer running...")

    log_content = state["log_content"]

    try:
        #Call llm to analyze log
        prompt=LOG_ANALYZER_PROMPT.format(log_content=log_content)
        analysis=chain.invoke(prompt)
        logger.info(f"✅ Log analysis complete ({len(analysis)} chars)")

        return{
            "log_analysis":analysis,
            "steps_completed": state["steps_completed"]+["log_analyzer"]
        }

    except Exception as e:
        logger.error(f"❌ Log Analyzer failed: {e}")
        return {
            "log_analysis": f"Error: {e}",
            "steps_completed": state["steps_completed"] + ["log_analyzer"],
            "errors": state["errors"] + [f"Log Analyzer: {e}"]
        }
