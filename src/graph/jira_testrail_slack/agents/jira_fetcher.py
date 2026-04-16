"""
Jira Fetcher Agent - Fetches Jira story and puts description into state
"""

from src.core import get_logger
from src.integrations import JiraClient

logger = get_logger("Jira Client to retrieve jira id")

client=JiraClient()

def jira_fetcher_agent(state):
    """Fetch Jira story and put description into state."""
    logger.info("🔍 Jira Fetcher running...")
    jira_key=state["jira_key"]
    summary = "This requirement is to test Payment Method Selection"
    description = """Given I'm on the checkout page
              - When I view payment options
              - Then I should see Credit Card, Debit Card, UPI, and Net Banking options"""

    try:
        issue=client.fetch_issue(jira_key)
        logger.info(f"✅ Fetched Jira issue: {jira_key} — {issue['summary']}")

        return{
            "jira_summary":issue["summary"],
            "jira_description":issue["description"],
            "steps_completed": state["steps_completed"] + ["jira_fetcher"]
        }
    except Exception as e:
        logger.error(f"❌ Jira Fetcher failed: {e}")
        return {
            "jira_summary": summary,
            "jira_description": description,
            "steps_completed": state["steps_completed"] + ["jira_fetcher"],
            "errors": state["errors"] + [f"Jira Fetcher: {e}"]
        }