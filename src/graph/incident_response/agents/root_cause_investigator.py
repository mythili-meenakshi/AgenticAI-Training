from langchain_core.output_parsers import StrOutputParser
from src.core import  get_logger,get_langchain_llm
from src.prompts import ROOT_CAUSE_PROMPT

logger = get_logger("root cause_analyzer_multi_agent - step 2")

# Initialize LLM and chain
llm = get_langchain_llm()
parser = StrOutputParser()
chain = llm | parser


def root_cause_investigator_agent(state):
    """Investigate and determine root cause."""
    logger.info("Root Cause Investigator running...")

    log_analysis=state["log_analysis"]
    log_content=state["log_content"]

    try:
        # Call LLM to find root cause
        prompt=ROOT_CAUSE_PROMPT.format(log_analysis=log_analysis, log_content=log_content)
        root_cause=chain.invoke(prompt)
        logger.info(f"✅ Root cause identified ({len(root_cause)} chars)")
        return {"root_cause": root_cause,"steps_completed":state["steps_completed"]+["root_cause_analyzer"]}
    except Exception as e:
        logger.error(f"❌ Root Cause Investigator failed: {e}")
        return {
            "root_cause": f"Error: {e}",
            "steps_completed": state["steps_completed"] + ["root_cause_investigator"],
            "errors": state["errors"] + [f"Root Cause Investigator: {e}"]
        }
