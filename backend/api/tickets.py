import uuid
import logging
from fastapi import APIRouter, HTTPException, BackgroundTasks, status
from pydantic import BaseModel
from datetime import datetime, UTC
from backend.state.ticket_state import TicketState
from backend.persistence import database
from backend.config.constants import STATUS_PROCESSING, NODE_START
from backend.graph.workflow import workflow
from backend.notifications.email import send_acknowledgement_email
from local_mcp.tools.tools import send_resolution_tool

logger = logging.getLogger("TicketsAPI")
router = APIRouter()

class CreateTicketRequest(BaseModel):
    title: str
    description: str
    user_email: str
    priority: str = "low"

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
        user_email=request.user_email,
        execution_trace=[]
    )
    
    # Record execution trace for the START node
    ticket.execution_trace.append({
        "node": NODE_START,
        "status": "SUCCESS",
        "time": datetime.now(UTC).isoformat(),
        "duration_ms": 0,
        "message": f"Ticket created: {request.title}"
    })
    
    # Save ticket in SQLite database
    database.create_ticket(ticket)
    
    background_tasks.add_task(run_graph_workflow, ticket_id)
    background_tasks.add_task(
        send_acknowledgement_email,
        ticket_id=ticket.ticket_id,
        title=ticket.title,
        user_email=ticket.user_email,
        access_token=ticket.access_token
    )
    
    # Return ticket details and access token
    return {
        "ticket_id": ticket_id,
        "thread_id": thread_id,
        "status": STATUS_PROCESSING,
        "access_token": ticket.access_token
    }

def run_graph_workflow(tid: str):
    ticket = database.get_ticket(tid)
    if not ticket:
        logger.error(f"Cannot trigger graph: Ticket {tid} not found in database")
        return
        
    logger.info(f"Triggering workflow execution for ticket: {tid}")
    try:
        final_state = workflow.invoke(
            ticket.model_dump(),
            config={"configurable": {"thread_id": ticket.thread_id}}
        )
        if isinstance(final_state, dict):
            final_ticket = TicketState(**final_state)
            database.update_ticket(final_ticket)
        elif isinstance(final_state, TicketState):
            database.update_ticket(final_state)
        logger.info(f"Workflow execution completed for ticket: {tid}")
    except Exception as e:
        logger.error(f"Workflow engine failed for ticket {tid}: {e}")
        ticket.execution_trace.append({
            "node": "WorkflowEngine",
            "status": "FAILED",
            "time": datetime.now(UTC).isoformat(),
            "duration_ms": 0,
            "message": f"Execution error: {str(e)}"
        })
        database.update_ticket(ticket)

@router.get("/escalated")
def list_escalated_tickets():
    tickets = database.list_tickets()
    escalated = []
    for t in tickets:
        if t.status == "waiting_human":
            escalated.append({
                "ticket_id": t.ticket_id,
                "title": t.title,
                "status": t.status,
                "created_at": t.created_at.isoformat()
            })
    return escalated

@router.get("/{ticket_id}")
def get_ticket(ticket_id: str):
    clean_id = ticket_id.strip() if ticket_id else ""
    ticket = database.get_ticket(clean_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    # Identify the current node from execution trace or status
    current_node = "START"
    if ticket.execution_trace:
        current_node = ticket.execution_trace[-1]["node"]
        
    # Match Section 6.2 Response
    return {
        "ticket_id": ticket.ticket_id,
        "thread_id": ticket.thread_id,
        "status": ticket.status,
        "current_status": ticket.status,
        "current_node": current_node,
        "trace": ticket.execution_trace
    }

@router.post("/{ticket_id}/resume")
def resume_workflow(ticket_id: str, request: ResumeTicketRequest, background_tasks: BackgroundTasks):
    ticket = database.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
        
    # Inject human response and update ticket status
    ticket.human_response = request.human_response
    
    ticket.execution_trace.append({
        "node": "HumanReview",
        "status": "SUCCESS",
        "time": datetime.now(UTC).isoformat(),
        "duration_ms": 0,
        "message": f"Human review processed. Approved: {request.approved}"
    })
    
    # Update status based on approval
    if request.approved:
        ticket.status = "resolved"
        database.update_ticket(ticket)
        background_tasks.add_task(
            send_resolution_tool,
            ticket_id=ticket.ticket_id,
            response_text=ticket.human_response,
            title=ticket.title,
            user_email=ticket.user_email,
            access_token=ticket.access_token
        )
    else:
        ticket.status = "processing"
        database.update_ticket(ticket)
        background_tasks.add_task(run_graph_workflow, ticket_id)
        
    # Match Section 6.7 response
    return {
        "status": "completed",
        "ticket_status": ticket.status
    }
