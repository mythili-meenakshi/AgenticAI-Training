#node is nothing but the functions of your test case agent call.
#wrap your code into functions.

"""
TestCase Generator - Node Functions
Every node function takes TestCaseState as input and TestCaseState as output
ITs like pass ball from one to other
"""
#System and path imports
import sys
from pathlib import Path
import json
import pandas as pd

#Our core utilities
from src.core import pick_requirement,get_logger,get_langchain_llm
from .state import TestCaseState
from src.prompts.testcase_prompts  import TESTCASE_SYSTEM_PROMPT

#Lang chain imports
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import  StrOutputParser

#Import vector store to read the knowledge base
from src.core import search_vector_store
from src.core import ConversationMemory, PersistentMemory

#create objects for the memory classes
conversation_memory = ConversationMemory(max_messages=20)
persistent_memory = PersistentMemory(collection_name="TestCase_RAG_Agent")

# Project paths - set paths for requirements, output.
ROOT = Path(__file__).resolve().parents[3]
REQ_DIR = ROOT / "data" / "requirements"
OUT_DIR = ROOT / "outputs" / "testcase_generated"
OUT_DIR.mkdir(parents=True, exist_ok=True)

#Initialise Logger
logger=get_logger('Test Case Agent--RAG Version')

# Get LLM
llm = get_langchain_llm()

# Get Parser
parser = StrOutputParser()

prompt_template = ChatPromptTemplate.from_messages( [  ("system", TESTCASE_SYSTEM_PROMPT),
    ("user", "Requirements: \n\n{requirement}")] )

# Build Chain using LECL (Pipe operator)
chain = prompt_template|llm|parser

##Instead of main method write the core code as functions.
#Each function takes State as input and returns state as output.
#Say you take requirement from plate 1, form test case and send to plate2
#Read error from llm output and send to plate 3


def read_requirements(state: TestCaseState) -> TestCaseState:
    # 1. Pick requirement file (from command line or auto-pick first)
    logger.info(f" Initiating requirement file read operation")
    #file_arg="data/requirements/payment_checkout_new.txt"
    file_arg = sys.argv[1] if len(sys.argv) > 1 else None
    req_file = pick_requirement(file_arg, str(REQ_DIR))
    requirement = req_file.read_text(encoding="utf-8")

    logger.info(f"Processing: {req_file.name}")
    print(requirement)
    return {"requirements": requirement}

def generate_tests(state: TestCaseState) -> TestCaseState:
    """ # 2. Build messages for LLM - Not required with Langchain
    # directly invoke the chain using system prompt and the requirements read from the text file"""
    retry_count = state.get("retry_count", 0)

    #Generate test cases with RAG context
    #Retrieve the context from the state
    logger.info("Invoking context from vector db")
    requirement = state.get("requirements", None)
    rag_context = state.get("retrieved_context", None)
    past_patterns = state.get("past_patterns", "")
    conv_history = state.get("conversation_history", [])

    # Build conversation context
    conv_context = ""

    if conv_history:
        recent=conv_history[-3:] #Last 3 messsages
        print(f"Recent: {recent}")
        conv_lines=[f"{msg['role']}: {msg['content']}..." for msg in recent]
        conv_context = "\\n".join(conv_lines)
        print(f"Converted conversation content {conv_context}")


    # Build enhanced prompt with context and the requirements
    user_message = f"""
    Context from our conversation: {conv_context if conv_context else "First interaction"}

    Based on the following company testing guidelines:{rag_context}
    ---
    Past test case patterns you've used:
    {past_patterns if past_patterns else "No past patterns yet"}
    
    Now generate test cases for this requirement: {requirement}"""

    print (f"user message: {user_message}")

    # Invoking the llm using langchain
    try:

        logger.info("Calling LLM via Langchain...")
        response = chain.invoke({"requirement": user_message})
        logger.info(f"Response type: {type(response)}, value: {response}")
        testcases = response if isinstance(response, list) else json.loads(response)
        logger.info(f"✅ Generated {len(testcases)} test cases")
        # Store in short-term memory
        conversation_memory.add_message("user", f"Generate tests: {requirement[:100]}...")
        conversation_memory.add_message("agent", f"Generated {len(testcases)} test cases")


        return {"testcases": testcases,"errors":[],"retry_count":retry_count+1,"validation_status": "pending"}

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse JSON: {e}")
        return {"testcases": [], "errors": [f"JSON parse error: {e}"],
                "retry_count":retry_count+1,"validation_status": "fail"}
    except Exception as e:
        logger.error(f"LLM call failed: {e}")
        return {"testcases": [], "errors": [f"LLM error: {e}"],
                "retry_count":retry_count+1,"validation_status": "fail"}

def save_output(state: TestCaseState) -> TestCaseState:
    """Take the testcases from the state and write the raw output file"""
    testcases = state["testcases"]
    errors = state["errors"]
    if not testcases:
        logger.warning("No test cases to save")
        return {}

    print("Test cases retrieved from state ",testcases)
    print("errors retrieved from state ", errors)
    # Process the response text
    # 4. Parse JSON response
    raw_file = OUT_DIR / "raw_output_langgraph_Positive.txt"
    raw_file.write_text(json.dumps(testcases, indent=2), encoding="utf-8")
    logger.info(f"📝 Raw output saved: {raw_file.relative_to(ROOT)}")

    # 5. Save as CSV
    csv_file = OUT_DIR / "test_cases_langgraph_Positive.csv"
    df = pd.DataFrame(testcases)
    print("DAta frame",df)
    df['steps'] = df['steps'].apply(lambda x: ' | '.join(x))
    df.to_csv(csv_file, index=False)
    logger.info(f"CSV saved to: {csv_file.relative_to(ROOT)}")
    logger.info("TestCase Agent (LangGraph) completed")

    # NEW: Store in long-term memory
    requirement = state.get("requirements", "")
    interaction = f"""Generated {len(testcases)} test cases for: {requirement[:100]}

    Test cases included:
    {', '.join([tc.get('id', 'N/A') for tc in testcases[:5]])}

    Priorities: {', '.join(set([tc.get('priority', 'N/A') for tc in testcases]))}"""

    print(f"Interaction that gets stored to vector DB {interaction}")

    persistent_memory.store_interaction(
        interaction=interaction,
        metadata={
            "agent": "testcase_generator",
            "type": "test_generation",
            "count": len(testcases)
        }
    )
    logger.info("Stored interaction in long-term memory")

    return {}


def validate_tests(state: TestCaseState) -> TestCaseState:
    testcases = state["testcases"]
    logger.info("Test cases retrieved from state ",testcases)

    logger.info("Validating test cases")
    if(len(testcases) < 2):
        logger.warning("Not enough test cases generated",len(testcases))
        return {"validation_status":"fail"}

    logger.info("Validating test steps in test cases")
    required_fields = ["id", "title", "steps", "expected", "priority"]
    for tc in testcases:
        if not isinstance(tc["steps"], list):
            logger.warning(f"Test case steps must be a list: {tc['steps']}")
            return {"validation_status":"fail"}

        missing=[f for f in required_fields if f not in tc]
        if missing:
            logger.warning(f"Validation FAILED: Missing fields {missing}")
            return {"validation_status": "fail"}

    logger.info("✅ Validation PASSED")
    return {"validation_status":"pass"}

def retry_generate(state: TestCaseState) -> TestCaseState:
    """Retry the generation process."""
    retry_count = state.get("retry_count", 0) + 1
    logger.warning(f"🔄 Retry attempt {retry_count}/3")

    # Generate test cases with RAG context
    # Retrieve the context from the state
    logger.info("Invoking context from vector db")
    requirement = state.get("requirements", None)
    context = state.get("retrieved_context", None)

    # Build enhanced prompt with context and the requirements
    user_message = f"""Based on the following company testing guidelines:{context}
       ---
       Now generate test cases for this requirement: {requirement}"""

    # Generate again (same logic as generate_tests)
    try:
        response = chain.invoke({"requirement": user_message})
        testcases = json.loads(response)
        logger.info(f"Regenerated {len(testcases)} test cases")

        return {
            "testcases": testcases,
            "errors": [],
            "retry_count": retry_count,
            "validation_status": "pending"
        }

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse JSON: {e}")
        return {
            "testcases": [],
            "errors": [f"JSON parse error: {e}"],
            "retry_count": retry_count,
            "validation_status": "fail"
        }
    except Exception as e:
        logger.error(f"LLM call failed: {e}")
        return {
            "testcases": [],
            "errors": [f"LLM error: {e}"],
            "retry_count": retry_count,
            "validation_status": "fail"
        }


def route_after_validation(state: TestCaseState) -> str:
    """Route the test cases after validation."""
    testcases = state["testcases"]
    validation_status = state["validation_status"]
    retry_count = state.get("retry_count", 0)

  # If passed validation → save
    if validation_status == "pass":
        logger.info("Validations Passed, routing to preview")
        return "preview"
    elif validation_status == "fail" and retry_count < 3:
        logger.warning(f"⚠️ Routing to RETRY (attempt {retry_count + 1}/3)")
        return "retry"
    else:
        logger.warning("Max retries reached")
        return "preview"


def show_preview(state: TestCaseState) -> TestCaseState:
    """Show preview of the test cases."""
    testcases = state.get("testcases",[])

    print("\n" + "=" * 60)
    print("📋 TEST CASES PREVIEW - AWAITING APPROVAL")
    print("=" * 60)

    for i, tc in enumerate(testcases, 1):
        print(f"\n[{i}] {tc.get('id', 'N/A')}: {tc.get('title', 'N/A')}")
        print(f"    Priority: {tc.get('priority', 'N/A')}")
        print(f"    Steps: {len(tc.get('steps', []))} steps")
        print(f"    Expected: {tc.get('expected', 'N/A')[:50]}...")

    print("\n" + "=" * 60)
    print(f"Total: {len(testcases)} test cases generated")
    print("=" * 60 + "\n")

    logger.info(f"Preview shown: {len(testcases)} test cases")
    return {"human_approval": "pending"}


#Private method
def _show_full_details(state: TestCaseState):
    """Show complete test case details."""
    testcases = state.get("testcases", [])

    print("\n" + "="*60)
    print("📝 FULL TEST CASE DETAILS")
    print("="*60)

    for i, tc in enumerate(testcases, 1):
        print(f"\n{'─'*60}")
        print(f"Test Case #{i}")
        print(f"{'─'*60}")
        print(f"ID:       {tc.get('id', 'N/A')}")
        print(f"Title:    {tc.get('title', 'N/A')}")
        print(f"Priority: {tc.get('priority', 'N/A')}")
        print(f"\nSteps:")
        for j, step in enumerate(tc.get('steps', []), 1):
            print(f"  {j}. {step}")
        print(f"\nExpected Result:")
        print(f"  {tc.get('expected', 'N/A')}")

    print("\n" + "="*60 + "\n")

def human_approval(state: TestCaseState) -> TestCaseState:

    """Wait for human approval decision"""
    print("🤔 What would you like to do?")
    print("  1. APPROVE - Save test cases")
    print("  2. REJECT - Regenerate test cases")
    print("  3. VIEW - Show full details")

    while True:
        choice = input("Choose an option: (1/2/3)").strip()

        if choice == "1":
            logger.info("✅ Human approved the test cases")
            return {"human_approval": "approved",
                "human_feedback": "Approved by user"}

        elif choice == "2":
            feedback = input("Why reject? (optional): ").strip()
            logger.info(f"❌ Rejected the test cases {feedback}")
            return {"human_approval": "rejected",
                "human_feedback":feedback or "No feedback provided"}
        elif choice == "3":
            _show_full_details(state)
            continue
        else:
            print("❌ Invalid choice. Please enter 1, 2, or 3.")

def route_after_human_approval(state: TestCaseState) -> str:
    """Decision after human approval """
    approval = state.get("human_approval", "N/A")
    if approval == "approved":
        logger.info("✅ Human approved - routing to SAVE")
        return "save"
    elif approval == "rejected":
        logger.warning("❌ Human rejected - routing to RETRY")
        return "retry"
    else:
        logger.warning("Unknown human approval decision, routing to save ")
        return "save"

### search vector db using the requirement and find the contest related to the requirement
# Set the retrieved context to State.
def retrieve_context(state: TestCaseState) -> TestCaseState:
    """Retrieve relevant testing guidelines from knowledge base."""

    requirement = state["requirements"]
    logger.info("Retrieving relevant testing guidelines...")

    # Search vector store
    results = search_vector_store(
        query=f"test case guidelines for: {requirement[:200]}",
        top_k=3
    )

    # Format context
    context_parts = []
    for i, (doc, score) in enumerate(results, 1):
        source = doc.metadata.get('source', 'Unknown').split('/')[-1]
        similarity = 1 - score

        logger.info(f"Retrieved [{i}] {source} (similarity: {similarity:.2f})")

        context_parts.append(f"[Source: {source}]\\n{doc.page_content}\\n")

    retrieved_context = "\n---\n".join(context_parts)

    logger.info(f"Retrieved {len(results)} relevant documents")

    return {"retrieved_context": retrieved_context}

def load_memories(state: TestCaseState) -> TestCaseState:
    """Load short-term and long-term memory."""
    requirement = state["requirements"]
    logger.info("Loading memories...")
    # Short-term: Get conversation history
    conversation_history = conversation_memory.get_history()
    logger.info(f"Loaded conversation history: {len(conversation_history)} messages")

    # Long-term: Retrieve similar past patterns
    past_pattern=persistent_memory.get_context( query=f"test case patterns for: {requirement[:200]}",
        top_k=2)
    if past_pattern:
        logger.info("Retrieved past test case patterns from long-term memory")
    else:
        logger.info("No relevant past patterns found")

    return {"conversation_history":conversation_history,
            "past_patterns":past_pattern}
