from fastapi import APIRouter, HTTPException
from backend.persistence import database

router = APIRouter()

@router.get("/{thread_id}")
def get_execution_history(thread_id: str):
    ticket = database.get_ticket_by_thread(thread_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Execution thread not found")
        
    # Match Section 6.8 Response
    return {
        "thread_id": ticket.thread_id,
        "current_status": ticket.status,
        "trace": ticket.execution_trace
    }
