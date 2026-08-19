import logging
import asyncio
from typing import List, Dict, Any, Optional
from knowledge_service import knowledge_service
from backend.config.settings import settings
from backend.notifications.email import send_resolution_email
from backend.notifications.slack import send_slack_alert_async

logger = logging.getLogger("MCPTools")

def search_knowledge_tool(query: str) -> List[Dict[str, Any]]:
    """
    Search the ChromaDB knowledge base for similar documents.
    """
    logger.info(f"MCP Tool search_knowledge called with query: '{query}'")
    try:
        results = knowledge_service.search_documents(query, top_k=settings.top_k)
        documents = results.get("documents", [])
        return documents
    except Exception as e:
        logger.error(f"MCP search_knowledge tool failed: {e}")
        return []

def notify_human_tool(ticket_id: str, title: str, confidence: float, reason: str) -> bool:
    """
    Escalate a ticket to human review (Slack notification).
    """
    logger.info(f"MCP Tool notify_human called for Ticket {ticket_id}")
    try:
        try:
            loop = asyncio.get_running_loop()
            is_running = True
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            is_running = False
            
        if is_running:
            loop.create_task(send_slack_alert_async(ticket_id, title, confidence, reason))
        else:
            loop.run_until_complete(send_slack_alert_async(ticket_id, title, confidence, reason))
    except Exception as e:
        logger.error(f"Slack alert dispatch failed inside notify_human_tool: {e}")
    return True

def send_resolution_tool(
    ticket_id: str,
    response_text: str,
    title: Optional[str] = None,
    user_email: Optional[str] = None,
    access_token: Optional[str] = None
) -> bool:
    """
    Send resolution response back to the user via Resend email.
    """
    logger.info(f"MCP Tool send_resolution called for Ticket {ticket_id}")
    try:
        send_resolution_email(
            ticket_id=ticket_id,
            title=title or "Support Request",
            response_text=response_text,
            user_email=user_email or "",
            access_token=access_token or ""
        )
        return True
    except Exception as e:
        logger.error(f"Failed to send email inside send_resolution_tool: {e}")
        return False

def log_execution_tool(ticket_id: str, node_name: str, event_message: str) -> bool:
    """
    Audit log ticket workflow execution event.
    """
    logger.info(f"MCP Tool log_execution called: Ticket={ticket_id}, Node={node_name}, Event={event_message}")
    return True
