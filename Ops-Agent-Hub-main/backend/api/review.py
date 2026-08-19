from fastapi import APIRouter, HTTPException
from backend.persistence import database

router = APIRouter()



@router.get("/{ticket_id}/review")
def review_ticket(ticket_id: str):
    ticket = database.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
        
    # Match Section 6.6 Response
    return {
        "title": ticket.title,
        "category": ticket.category or "General",
        "ticket": ticket.raw_text,
        "retrieved_documents": ticket.retrieved_documents,
        "draft_response": ticket.draft_response or "",
        "confidence": ticket.resolution_confidence or 0.0,
        "reason": ticket.escalation_reason or "Verification Pending"
    }
