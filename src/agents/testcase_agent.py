import sys
from pathlib import Path
from src.core import chat,pick_requirement,parse_json_safely,pick_log_file,save_as_csv,get_logger,print_summary
import time

logger=get_logger('Test Case Agent')

# Project paths - set paths for requirements, output.
ROOT = Path(__file__).resolve().parents[2]
REQ_DIR = ROOT / "data" / "requirements"
OUT_DIR = ROOT / "outputs" / "testcase_generated"
OUT_DIR.mkdir(parents=True, exist_ok=True)


###It sets the context and rules for the LLM to be followed. Meaning the ROLE , OUTPUT Format , Points to note
###Actual content to be read and act upon is given in the /data/requirements

SYSTEM_PROMPT = """You are a QA engineer. Generate test cases from requirements.

Return ONLY a JSON array with this structure:
[
  {
    "id": "TC-001",
    "title": "Short test title",
    "steps": ["Step 1", "Step 2", "Step 3"],
    "expected": "Expected result",
    "priority": "High"
  }
]

Rules:
- Return 5 test cases
- Cover only positive scenarios
- Keep steps clear and actionable
- Priority: High, Medium, or Low
- Return ONLY JSON, no markdown fences"""


def main():
    """Run the test case generator agent."""
    ##Initialise variables
    start_time = time.time()
    llm_count=0
    metadata=None

    try:

        # 1. Pick requirement file (from command line or auto-pick first)
        file_arg = sys.argv[1] if len(sys.argv) > 1 else None
        req_file = pick_requirement(file_arg, REQ_DIR)
        requirement = req_file.read_text(encoding="utf-8")

        logger.info(f"Processing: {req_file.name}")

        # 2. Build messages for LLM
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Requirement:\n\n{requirement}"}
        ]

        # 3. Call LLM
        logger.info("🤖 Calling LLM...")
        response = chat(messages)
        llm_count+=1

        #get the result as a dictionary containing result text and metadata information
        result=response["response"]
        metadata = response["metadata"]

        #USe the metadata information to print the stats
        logger.debug(f"LLM call: {metadata['provider']}/{metadata['model']}, "
                     f"{metadata['total_tokens']} tokens, {metadata['duration_secs']}ms")

        logger.info(f"Cost: ${metadata['cost_usd']:.6f} ({metadata['total_tokens']} tokens)")

        #Process the response text
        # 4. Parse JSON response
        raw_file = OUT_DIR / "raw_output_positive.txt"
        test_cases = parse_json_safely(result, raw_file)

        logger.info(f"✅ Generated {len(test_cases)} test cases")
        logger.info(f"📝 Raw output saved: {raw_file.relative_to(ROOT)}")

        # 5. Save as CSV
        csv_file = OUT_DIR / "test_cases_positive.csv"
        save_as_csv(test_cases, csv_file)

        logger.info(f"Generated test cases: {len(test_cases)}")
        logger.info(f"Raw Text saved to: {raw_file}")
        logger.info(f"CSV saved to: {csv_file}")

        #Print the summary of the  overall activity
        # Success summary
        duration = time.time() - start_time
        print_summary(duration, metadata, llm_count, "Success")

    #Handle exception if calling LLM itselkf fails or file not found error
    except Exception as e:
        # Error summary
        logger.error(f"Test Case Generator Agent failed: {e}")
        duration = time.time() - start_time

        # Create dummy metadata if LLM wasn't called
        if metadata is None:
            metadata = {
                "total_tokens": 0,
                "cost_usd": 0.0,
                "provider": "N/A",
                "model": "N/A"
            }

        print_summary(duration, metadata, llm_count, "Failed")
        raise




if __name__ == "__main__":
    main()