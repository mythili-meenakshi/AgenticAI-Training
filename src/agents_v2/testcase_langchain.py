"""
TestCase Generator Agent - Langchain Version
Generates test cases from requirements using Langchain.
"""

import sys
from pathlib import Path
import json
import pandas as pd

#Our core utilities
from src.core import pick_requirement,get_logger,print_summary,get_langchain_llm
from src.prompts.testcase_prompts  import TESTCASE_SYSTEM_PROMPT

#Lang chain imports
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser


# Project paths - set paths for requirements, output.
ROOT = Path(__file__).resolve().parents[2]
REQ_DIR = ROOT / "data" / "requirements"
OUT_DIR = ROOT / "outputs" / "testcase_generated"
OUT_DIR.mkdir(parents=True, exist_ok=True)

#Initialise Logger
logger=get_logger('Test Case Agent-- LangChain Version')

# Get LLM
llm = get_langchain_llm()

# Get Parser
parser = JsonOutputParser()

prompt_template = ChatPromptTemplate.from_messages( [  ("system", TESTCASE_SYSTEM_PROMPT),
    ("user", "Requirements: \n\n{requirement}")] )

# Build Chain using LECL (Pipe operator)
chain = prompt_template|llm|parser

def main():
    # 1. Pick requirement file (from command line or auto-pick first)
    file_arg = sys.argv[1] if len(sys.argv) > 1 else None
    req_file = pick_requirement(file_arg, REQ_DIR)
    requirement = req_file.read_text(encoding="utf-8")

    logger.info(f"Processing: {req_file.name}")

    # 2. Build messages for LLM - Not required with Langchain
    # directly invoke the chain using system prompt and the requirements read from the text file

    #Invoking the llm using langchain
    logger.info("Calling LLM via Langchain...")
    testcases =chain.invoke({"requirement": requirement})
    print("Output type",type(testcases))

    # Process the response text
    # 4. Parse JSON response
    raw_file = OUT_DIR / "raw_output_langchain_positive.txt"
    raw_file.write_text(json.dumps(testcases, indent=2), encoding="utf-8")

    logger.info(f"✅ Generated {len(testcases)} test cases")
    logger.info(f"📝 Raw output saved: {raw_file.relative_to(ROOT)}")

    # 5. Save as CSV
    csv_file = OUT_DIR / "test_cases_langchain_positive.csv"
    df = pd.DataFrame(testcases)
    df['steps'] = df['steps'].apply(lambda x: ' | '.join(x))
    df.to_csv(csv_file, index=False)

    logger.info(f"✅ Generated {len(testcases)} test cases")
    logger.info(f"📝 Raw output saved: {raw_file.relative_to(ROOT)}")
    logger.info(f"CSV saved to: {csv_file.relative_to(ROOT)}")
    logger.info("TestCase Agent (Langchain) completed")

if __name__ == "__main__":
    main()