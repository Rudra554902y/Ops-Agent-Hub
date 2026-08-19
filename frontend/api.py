import requests
from typing import List, Dict, Any, Optional
from frontend.config import BACKEND_BASE_URL

class APIClient:
    @staticmethod
    def create_ticket(title: str, description: str, user_email: str) -> Dict[str, Any]:
        """
        Create a support ticket.
        Endpoint: POST /tickets/
        """
        url = f"{BACKEND_BASE_URL.rstrip('/')}/tickets/"
        payload = {
            "title": title,
            "description": description,
            "priority": "low",
            "user_email": user_email
        }
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def track_ticket(token: str) -> Dict[str, Any]:
        """
        Track ticket progress and resolution.
        Endpoint: GET /api/tickets/track?token={token}
        """
        url = f"{BACKEND_BASE_URL.rstrip('/')}/api/tickets/track"
        params = {"token": token}
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def get_escalated_tickets() -> List[Dict[str, Any]]:
        """
        List all escalated tickets (waiting_human status).
        Endpoint: GET /tickets/escalated
        """
        url = f"{BACKEND_BASE_URL.rstrip('/')}/tickets/escalated"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def get_ticket_review(ticket_id: str) -> Dict[str, Any]:
        """
        Fetch details for human review of a specific ticket.
        Endpoint: GET /tickets/{ticket_id}/review
        """
        clean_id = ticket_id.strip() if ticket_id else ""
        url = f"{BACKEND_BASE_URL.rstrip('/')}/tickets/{clean_id}/review"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def get_ticket(ticket_id: str) -> Dict[str, Any]:
        """
        Fetch details of a specific ticket.
        Endpoint: GET /tickets/{ticket_id}
        """
        clean_id = ticket_id.strip() if ticket_id else ""
        url = f"{BACKEND_BASE_URL.rstrip('/')}/tickets/{clean_id}"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def resume_ticket(ticket_id: str, human_response: str, approved: bool) -> Dict[str, Any]:
        """
        Resume workflow with human approval or rejection feedback.
        Endpoint: POST /tickets/{ticket_id}/resume
        """
        url = f"{BACKEND_BASE_URL.rstrip('/')}/tickets/{ticket_id}/resume"
        payload = {
            "human_response": human_response,
            "approved": approved
        }
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def get_execution_trace(thread_id: str) -> Dict[str, Any]:
        """
        Fetch execution trace log history for debugging.
        Endpoint: GET /executions/{thread_id}
        """
        url = f"{BACKEND_BASE_URL.rstrip('/')}/executions/{thread_id}"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def upload_document(file_content: bytes, filename: str, category: str, description: str) -> Dict[str, Any]:
        """
        Upload a KB documentation file (TXT, MD, PDF, DOCX).
        Endpoint: POST /knowledge/upload
        """
        url = f"{BACKEND_BASE_URL.rstrip('/')}/knowledge/upload"
        files = {"file": (filename, file_content)}
        data = {
            "category": category,
            "description": description
        }
        response = requests.post(url, files=files, data=data, timeout=15)
        response.raise_for_status()
        return response.json()
