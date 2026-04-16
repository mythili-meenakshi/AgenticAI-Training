"""
Log Analyzer  Agent - Langchain Version
Analyser logs and creates summary using Langchain.
"""

import sys
from datetime import time
from pathlib import Path
import json
import time
import os

##Import utilities from our packages
from src.core import  pick_log_file,get_logger, get_langchain_llm,calculate_cost

#Import prompt
from src.prompts.loganalyzer_prompt import  LOGANALYZER_SYSTEM_PROMPT

#Lang chain imports
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from .state import LogAnalyzerState
from src.core import search_vector_store

#Import memory functions
from src.core import ConversationMemory,PersistentMemory

conversation_memory = ConversationMemory(max_messages=10)
persistent_memory = PersistentMemory(collection_name="LogAnalyzer_RAG_Memory")


# Project paths
ROOT = Path(__file__).resolve().parents[3]
LOG_DIR = ROOT / "data" / "logs"
OUT_DIR = ROOT / "outputs" / "log_analyzer"
OUT_DIR.mkdir(parents=True, exist_ok=True)
PROVIDER=os.environ.get("PROVIDER")
MODEL=os.environ.get("MODEL")

# Logger
logger = get_logger("log_analyzer_agent -- RAG Memory version")

# Get LLM
llm = get_langchain_llm()

# Get string output ParserCreates a JSON output parser that will automatically parse the LLM's
# raw text response into a Python dictionary/list.
# This assumes the LLM will respond with valid JSON.
parser = StrOutputParser()

##Builds a chat prompt template with two roles:
##system — Injects LOGANALYZER_SYSTEM_PROMPT, a pre-written instruction that tells the LLM how to behave(e.g., "You are a log analyzer...")
#user — A dynamic message with a placeholder {log_content}, which gets filled in at runtime with actual input

prompt_template = ChatPromptTemplate.from_messages( [  ("system", LOGANALYZER_SYSTEM_PROMPT),
    ("user", "Log Data: \n\n{log_content}") ] )

# Build Chain using LECL (Pipe operator)LangChain Expression Language)
chain = prompt_template|llm|parser

def read_logfile(state : LogAnalyzerState) -> LogAnalyzerState:
    """Read the log file content. return the log_content to state to be used by next function"""
    # 1. Pick log file from command prompt and read log file content
    file_arg = sys.argv[1] if len(sys.argv) > 1 else None
    log_file = pick_log_file(file_arg, LOG_DIR)
    log_content = log_file.read_text(encoding="utf-8")
    logger.info(f"📄 Analyzing: {log_file.name}")
    logger.info(f"📏 Log size: {len(log_content)} characters")
    return {"log_content": log_content}

def analyze_log(state : LogAnalyzerState) -> LogAnalyzerState:
    """Analyze log with RAG context (troubleshooting guides)."""
    logger.info("Analyzing log with troubleshooting guides...")

    log_content = state["log_content"]
    context = state.get("retrieved_context", "")
    past_patterns = state.get("past_patterns", "")
    conversation_history = state.get("conversation_history", [])

    # Build enhanced prompt with context
    user_message = f"""Based on the following troubleshooting guides: {context}
    and past pattern of error occurence {past_patterns if past_patterns else "No past patterns yet"}
    and recent conversations {conversation_history if conversation_history else "first interaction"}
    Now analyze this log:{log_content}"""

    try:

        start_time=time.time()
        # 3. Call LLM (single call for all outputs)
        logger.info("🤖 calling LLM via Langchain for log analysis...")
        log_analysis_response = chain.invoke({"log_content": user_message})
        end_time = (time.time() - start_time)*1000
        logger.info(f" time elapsed:{end_time} seconds")
        logger.info("LLM Call complete")


        # split results into 3 parts
        logger.info("Splitting llm results into Technical report, JSON and Executive summary")
        text_report, json_text, exec_summary=_split_file(log_analysis_response)

        logger.info("Estimating Tokens consumed and cost analysis")
        _estimate_tokens(LOGANALYZER_SYSTEM_PROMPT, state["log_content"], log_analysis_response)

        #Writing raw file
        raw_file = OUT_DIR / "log_analysis_response.txt"
        logger.info(f"Writing the llm raw output{raw_file.relative_to(ROOT)}")
        raw_file.write_text(log_analysis_response)

        # Store in short-term memory
        conversation_memory.add_message("user", f"Analyze log: {log_content[:100]}...")
        conversation_memory.add_message("agent", f"Analyzed log with {len(text_report)} chars")

        #Return the 3 part results to staate
        return {"analysis_text": text_report ,"analysis_json":json_text,"executive_summary": exec_summary,"errors":[]}


    except Exception as e:
        logger.info("Exception occurred {e}",e)
        logger.error(f"LLM call failed: {e}")
        return {"analysis_text": "","analysis_json": {}, "executive_summary": "","errors": [f"LLM error: {e}"]}

def save_output(state : LogAnalyzerState) -> LogAnalyzerState:
    # 5. Save text report
    report_file = OUT_DIR / "log_analysis_langraph.txt"
    report_file.write_text(state["analysis_text"], encoding="utf-8")

    # 6. Save JSON
    try:
        json_data = json.loads(state["analysis_json"])
        json_file = OUT_DIR / "log_analysis_langgraph.json"
        json_file.write_text(json.dumps(json_data, indent=2), encoding="utf-8")
        logger.info(f"📊 JSON saved: {json_file.relative_to(ROOT)}")
    except json.JSONDecodeError as e:
        print(f"⚠️  JSON parsing failed: {e}")

    # 7. Save executive summary
    exec_file = OUT_DIR / f"logfile_executive_langgraph.txt"
    exec_file.write_text(state["executive_summary"], encoding="utf-8")

    #completion statements
    logger.info(f"✅ Analysis complete")
    logger.info(f"📝 Technical report: {report_file.relative_to(ROOT)}")
    logger.info(f"👔 Executive summary: {exec_file.relative_to(ROOT)}")
    logger.info("Log Analyzer (Langchain) completed")

    # NEW: Store in long-term memory
    log_preview = state.get("log_content", "")[:200]
    json_summary = state.get("analysis_json", {})
    error_count = json_summary.get("error_count", 0)
    severity = json_summary.get("severity", "unknown")

    interaction = f"""Analyzed log with {error_count} errors (severity: {severity})

    Log preview: {log_preview}

    Root causes: {', '.join(json_summary.get('root_causes', [])[:3])}
    Recommendations: {', '.join(json_summary.get('recommendations', [])[:2])}"""

    persistent_memory.store_interaction(
        interaction=interaction,
        metadata={
            "agent": "log_analyzer",
            "type": "incident_analysis",
            "error_count": error_count,
            "severity": severity
        }
    )
    logger.info("Stored analysis in long-term memory")

    return{}

def _split_file(log_analysis_response) -> tuple:
    # 4. Split response into 3 parts: text, JSON, executive
    text_report = log_analysis_response
    json_text = '{"error": "No JSON generated"}'
    exec_summary = "Executive summary not generated."

    # Extract JSON
    if "```json" in log_analysis_response:
        parts = log_analysis_response.split("```json")
        text_report = parts[0].strip()
        remainder = parts[1]

        if "```" in remainder:
            json_block = remainder.split("```")[0].strip()
            json_text = json_block

            # Extract executive summary
            after_json = remainder.split("```", 1)[1]
            if "---EXECUTIVE---" in after_json:
                exec_parts = after_json.split("---EXECUTIVE---")
                exec_summary = exec_parts[1].strip()
    return text_report,json_text,exec_summary

def _estimate_tokens(system_prompt,user_text,response_text):
    ##Estimate tokens consumed
    prompt_text = len(system_prompt)//4
    prompt_tokens = len(user_text) // 4
    response_tokens = len(response_text) // 4
    total_tokens=prompt_tokens+response_tokens
    cost = calculate_cost(PROVIDER, MODEL, prompt_tokens, response_tokens)
    logger.info(f"✅ PROVIDER:{PROVIDER}")
    logger.info(f"✅ MODEL:{MODEL}")
    logger.info(f"✅ Tokens consumed:{total_tokens}")
    logger.info(f"Cost incurred {cost}")

def retrieve_context(state: LogAnalyzerState) -> LogAnalyzerState:
    """Retrieve relevant troubleshooting guides from knowledge base."""

    log_content = state["log_content"]

    # Extract key error patterns from log (first 500 chars)
    log_preview = log_content[:500]

    logger.info("Retrieving relevant troubleshooting guides...")

    # Search vector store
    results = search_vector_store(
        query=f"troubleshooting guide for: {log_preview}",
        top_k=3
    )

    # Format context
    context_parts = []
    for i, (doc, score) in enumerate(results, 1):
        source = doc.metadata.get('source', 'Unknown').split('/')[-1]
        similarity = 1 - score

        logger.info(f"Retrieved [{i}] {source} (similarity: {similarity:.2f})")

        context_parts.append(f"[Source: {source}]\\n{doc.page_content}\\n")

    retrieved_context = "\\n---\\n".join(context_parts)

    logger.info(f"Retrieved {len(results)} relevant troubleshooting guides")

    return {"retrieved_context": retrieved_context}

def load_memories(state: LogAnalyzerState) -> LogAnalyzerState:
    """Load short-term and long-term memory."""
    log_content = state["log_content"]
    logger.info("Loading memories...")
    # Short-term: Get conversation history
    conversation_history = conversation_memory.get_history()
    logger.info(f"Loaded conversation history: {len(conversation_history)} messages")

    # Long-term: Retrieve similar past patterns
    past_pattern=persistent_memory.get_context( query=f"Troubleshooting patterns for : {log_content[:400]}",
        top_k=2)
    if past_pattern:
        logger.info("Retrieved trouble shooting  patterns from long-term memory")
    else:
        logger.info("No relevant past patterns found")

    return {"conversation_history":conversation_history,
            "past_patterns":past_pattern}
