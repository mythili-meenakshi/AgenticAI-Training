"""
Incident Response Multi-Agent System - Shared State
"""

from typing import TypedDict,Dict,List,Optional

class IncidentState(TypedDict):
    """Shared state for all agents in incident response workflow."""

    #Input
    log_content:str #Input log file

    # Routing
    next_agent: str  # Which agent to call next

    # Agent Results
    log_analysis : Optional[str]  #Output from log analyzer agent
    root_cause : Optional[str] #Output from root cause analyzer agent
    solution : Optional[str] #Output from solution recommender

    # Final Output
    incident_report: str  # Compiled by Supervisor

    # Metadata
    steps_completed: List[str]            # Track progress
    errors: List[str]                     # Track errors