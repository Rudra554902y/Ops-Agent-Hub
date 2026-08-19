import logging
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.persistence import database

logger = logging.getLogger("TrackingAPI")
router = APIRouter()

class TicketTrackingResponse(BaseModel):
    ticket_id: str
    title: str
    status: str
    created_at: datetime
    updated_at: datetime
    resolution: Optional[str] = None
    resolved_at: Optional[str] = None

@router.get("/api/tickets/track", response_model=TicketTrackingResponse)
@router.get("/tickets/track", response_model=TicketTrackingResponse)
@router.get("/api/tickets/resolution", response_model=TicketTrackingResponse)
@router.get("/tickets/resolution", response_model=TicketTrackingResponse)
def track_ticket(token: str):
    if not token:
        raise HTTPException(status_code=400, detail="Token parameter is required")
        
    ticket = database.get_ticket_by_token(token)
    if not ticket:
        # Fallback to checking by ticket_id directly
        ticket = database.get_ticket(token)
    if not ticket:
        logger.info(f"Tracking lookup failed for query: {token}")
        raise HTTPException(status_code=404, detail="Ticket not found")
        
    # Build tracking response based on resolved state
    if ticket.status == "resolved":
        # Prefer human-approved response over AI-generated draft response
        resolution = ticket.human_response or ticket.draft_response or "Resolved."
        resolved_at_val = ticket.resolved_at or ticket.updated_at.isoformat()
    else:
        # Hide any AI draft responses, confidence, traces or internal metadata before resolution
        resolution = None
        resolved_at_val = None
        
    return {
        "ticket_id": ticket.ticket_id,
        "title": ticket.title,
        "status": ticket.status,
        "created_at": ticket.created_at,
        "updated_at": ticket.updated_at,
        "resolution": resolution,
        "resolved_at": resolved_at_val
    }
