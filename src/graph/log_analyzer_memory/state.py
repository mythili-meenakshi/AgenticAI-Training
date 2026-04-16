"""
Log Analyzer State
"""

from typing import List,TypedDict,Dict


##state always takes TypedDict as input and retains updated TypedDict after every call
##Definition of the initialised variables and values to be passed between each functions

class LogAnalyzerState(TypedDict):
    log_content : str
    retrieved_context: str
    conversation_history: List[Dict]  # Short term memory
    past_patterns: str  # Long term memory
    analysis_text : str
    analysis_json: Dict
    executive_summary : str
    errors : List[str]