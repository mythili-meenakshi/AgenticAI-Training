"""
Jira Client - Fetches details from Jira
"""

import os
from dotenv import load_dotenv
import httpx

load_dotenv()

class JiraClient:

    def __init__(self):
        self.base_url = os.getenv("JIRA_BASE_URL")
        self.token = os.getenv("JIRA_TOKEN")
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

    def fetch_issue(self,issue_key:str) -> dict:
        """Fetch a Jira issue and returns a clean description for LLM to read
            Replacement for requirement file"""
        url = f"{self.base_url}/rest/api/3/issue/{issue_key}"
        response = httpx.get(url, headers=self.headers)
        response.raise_for_status()
        data=response.json()

        print(f"Actual Json response from Jira {data}")

        fields = data.get("fields", {})
        adf_description = fields.get("description", {})

        print(f"description as retrieved from Jira: {adf_description}")

        return {
             "key": data.get("key"),
            "summary": fields.get("summary", ""),
            "description_text": self._extract_text(adf_description),
            "priority": fields.get("priority", {}).get("name", ""),
            "status": fields.get("status", {}).get("name", "")
        }

    def _extract_text(self, node:dict) -> str:
        """Extract text from Jira issue"""
        """Recursively extract plain text from an ADF (Atlassian Document Format) node."""
        if not node or not isinstance(node, dict):
            return ""

        # Base case: this node is a text leaf
        if node.get("type") == "text":
            return node.get("text", "")

        # Recursive case: walk all children
        parts = []
        for child in node.get("content", []):
            parts.append(self._extract_text(child))

        return "\n".join(part for part in parts if part)





