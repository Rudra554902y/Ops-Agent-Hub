from datetime import datetime
from backend.state.ticket_state import TicketState
from backend.config.constants import (
    NODE_TRIAGE, NODE_KNOWLEDGE, NODE_ACTION, NODE_VALIDATION
)

def triage_agent_node(state: TicketState) -> dict:
    start_time = datetime.utcnow()
    
    # Simulate Triage Agent (Day 1 Mock Output)
    category = "VPN"
    severity = "medium"
    confidence = 0.91
    
    duration = int((datetime.utcnow() - start_time).total_seconds() * 1000)
    
    # Create execution trace record (Blueprint Page 4)
    trace_record = {
        "node": NODE_TRIAGE,
        "status": "SUCCESS",
        "time": start_time.isoformat(),
        "duration_ms": duration,
        "message": f"Triage complete: Category={category}, Severity={severity}, Confidence={confidence}"
    }
    
    # Return fields to update (State Ownership: category, severity, triage_confidence)
    return {
        "category": category,
        "severity": severity,
        "triage_confidence": confidence,
        "execution_trace": state.execution_trace + [trace_record]
    }

def knowledge_agent_node(state: TicketState) -> dict:
    start_time = datetime.utcnow()
    
    # Simulate Knowledge retrieval (Day 1 Mock Output)
    retrieved_docs = ["Document reference details: Reset local VPN profile configurations."]
    retrieval_score = 0.92
    
    duration = int((datetime.utcnow() - start_time).total_seconds() * 1000)
    
    trace_record = {
        "node": NODE_KNOWLEDGE,
        "status": "SUCCESS",
        "time": start_time.isoformat(),
        "duration_ms": duration,
        "message": f"{len(retrieved_docs)} documents retrieved (Score={retrieval_score})"
    }
    
    # Return fields to update (State Ownership: retrieved_documents, retrieval_score)
    return {
        "retrieved_documents": retrieved_docs,
        "retrieval_score": retrieval_score,
        "execution_trace": state.execution_trace + [trace_record]
    }

def action_agent_node(state: TicketState) -> dict:
    start_time = datetime.utcnow()
    
    # Simulate Action Agent response draft (Day 1 Mock Output)
    draft_response = "We recommend resetting your local VPN configuration files by running the reset command."
    resolution_confidence = 0.84
    
    duration = int((datetime.utcnow() - start_time).total_seconds() * 1000)
    
    trace_record = {
        "node": NODE_ACTION,
        "status": "SUCCESS",
        "time": start_time.isoformat(),
        "duration_ms": duration,
        "message": f"Draft response generated with resolution confidence {resolution_confidence}"
    }
    
    # Return fields to update (State Ownership: draft_response, resolution_confidence)
    return {
        "draft_response": draft_response,
        "resolution_confidence": resolution_confidence,
        "execution_trace": state.execution_trace + [trace_record]
    }

def validation_agent_node(state: TicketState) -> dict:
    start_time = datetime.utcnow()
    
    # Simulate Validation Agent (Day 1 Mock Output)
    # Check if confidence >= resolution threshold (0.80)
    decision = "Resolve" if (state.resolution_confidence or 0.0) >= 0.80 else "Escalate"
    reason = "High Confidence" if decision == "Resolve" else "Low Retrieval/Action Confidence"
    
    duration = int((datetime.utcnow() - start_time).total_seconds() * 1000)
    
    trace_record = {
        "node": NODE_VALIDATION,
        "status": "SUCCESS",
        "time": start_time.isoformat(),
        "duration_ms": duration,
        "message": f"Validation complete: Decision={decision}, Reason={reason}"
    }
    
    # Return fields to update (State Ownership: validation_result, escalation_reason)
    return {
        "validation_result": decision,
        "escalation_reason": reason,
        "execution_trace": state.execution_trace + [trace_record]
    }
