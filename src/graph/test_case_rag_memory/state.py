from typing import TypedDict,List,Dict

#First create a structure for the graph 
#Create a structure and save the table plates . like we give input as requirements, pass it to llm
#get the test case as json and also get the errors if any. whats passed from one function to other is stored in
#state
class TestCaseState(TypedDict):
    requirements:str
    retrieved_context: str  #Taken context from RAG
    conversation_history: List[Dict]  #Short term memory
    past_patterns: str   #Long term memory
    testcases:List[Dict]
    errors:List[str]
    validation_status:str # "Pass" | "Fail"
    retry_count:int
    human_approval:str  # "pending" | "approved" | "rejected"
    human_feedback:str