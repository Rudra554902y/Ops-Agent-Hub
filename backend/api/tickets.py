import uuid
from fastapi import APIRouter, HTTPException, BackgroundTasks, status
from pydantic import BaseModel
from datetime import datetime
from backend.state.ticket_state import TicketState
from backend.persistence import database
from backend.config.constants import STATUS_PROCESSING, NODE_START

router = APIRouter()

class CreateTicketRequest(BaseModel):
    title: str
    description: str
    priority: str

class ResumeTicketRequest(BaseModel):
    human_response: str
    approved: bool

@router.post("", status_code=status.HTTP_201_CREATED)
def create_ticket(request: CreateTicketRequest, background_tasks: BackgroundTasks):
    ticket_id = f"TKT-{uuid.uuid4().hex[:6].upper()}"
    thread_id = f"graph-{uuid.uuid4().hex[:6].lower()}"
    
    # Initialize TicketState as per START node responsibilities (Blueprint page 3)
    ticket = TicketState(
        ticket_id=ticket_id,
        thread_id=thread_id,
        raw_text=request.description,
        title=request.title,
        priority=request.priority,
        status=STATUS_PROCESSING,
        execution_trace=[]
    )
    
    # Record execution trace for the START node
    ticket.execution_trace.append({
        "node": NODE_START,
        "status": "SUCCESS",
        "time": datetime.utcnow().isoformat(),
        "duration_ms": 0,
        "message": f"Ticket created: {request.title}"
    })
    
    # Save ticket in SQLite database
    database.create_ticket(ticket)
    
    # Define placeholder execution in background task for Day 1
    def run_graph_skeleton(tid: str):
        # We can implement the graph trigger here on Day 2
        pass
        
    background_tasks.add_task(run_graph_skeleton, ticket_id)
    
    # Match Section 6.1 Response
    return {
        "ticket_id": ticket_id,
        "thread_id": thread_id,
        "status": STATUS_PROCESSING
    }

@router.get("/{ticket_id}")
def get_ticket(ticket_id: str):
    ticket = database.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    # Identify the current node from execution trace or status
    current_node = "START"
    if ticket.execution_trace:
        current_node = ticket.execution_trace[-1]["node"]
        
    # Match Section 6.2 Response
    return {
        "ticket_id": ticket.ticket_id,
        "status": ticket.status,
        "current_node": current_node,
        "trace": ticket.execution_trace
    }

@router.post("/{ticket_id}/resume")
def resume_workflow(ticket_id: str, request: ResumeTicketRequest):
    ticket = database.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
        
    # Inject human response and update ticket status
    ticket.human_response = request.human_response
    
    ticket.execution_trace.append({
        "node": "HumanReview",
        "status": "SUCCESS",
        "time": datetime.utcnow().isoformat(),
        "duration_ms": 0,
        "message": f"Human review processed. Approved: {request.approved}"
    })
    
    # Update status based on approval
    if request.approved:
        ticket.status = "resolved"
    else:
        ticket.status = "processing"
        
    database.update_ticket(ticket)
    
    # Day 1: Mock return matching Section 6.7 response
    return {
        "status": "completed",
        "ticket_status": ticket.status
    }
