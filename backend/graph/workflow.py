from langgraph.graph import StateGraph, END
from backend.state.ticket_state import TicketState
from backend.persistence import database
from backend.graph.nodes import (
    triage_agent_node, knowledge_agent_node, action_agent_node, validation_agent_node
)
from backend.graph.router import route_after_validation
from backend.config.constants import (
    NODE_TRIAGE, NODE_KNOWLEDGE, NODE_ACTION, NODE_VALIDATION, STATUS_RESOLVED, STATUS_WAITING_HUMAN
)

def resolve_ticket_node(state: TicketState) -> dict:
    # Action node to resolve ticket
    # In Day 2 we will trigger MCP send_resolution()
    new_state = {
        "status": STATUS_RESOLVED
    }
    # Update SQLite database
    state_to_update = state.copy(update=new_state)
    database.update_ticket(state_to_update)
    return new_state

def escalate_ticket_node(state: TicketState) -> dict:
    # Action node to escalate ticket
    # In Day 2 we will trigger SQLite Checkpoint and MCP notify_human() (Slack notification)
    new_state = {
        "status": STATUS_WAITING_HUMAN
    }
    state_to_update = state.copy(update=new_state)
    database.update_ticket(state_to_update)
    return new_state

def build_workflow() -> StateGraph:
    builder = StateGraph(TicketState)
    
    # Register graph nodes
    builder.add_node(NODE_TRIAGE, triage_agent_node)
    builder.add_node(NODE_KNOWLEDGE, knowledge_agent_node)
    builder.add_node(NODE_ACTION, action_agent_node)
    builder.add_node(NODE_VALIDATION, validation_agent_node)
    builder.add_node("ResolveTicket", resolve_ticket_node)
    builder.add_node("EscalateTicket", escalate_ticket_node)
    
    # Establish execution flow
    builder.set_entry_point(NODE_TRIAGE)
    
    builder.add_edge(NODE_TRIAGE, NODE_KNOWLEDGE)
    builder.add_edge(NODE_KNOWLEDGE, NODE_ACTION)
    builder.add_edge(NODE_ACTION, NODE_VALIDATION)
    
    # Validation routing
    builder.add_conditional_edges(
        NODE_VALIDATION,
        route_after_validation,
        {
            "resolve": "ResolveTicket",
            "escalate": "EscalateTicket"
        }
    )
    
    builder.add_edge("ResolveTicket", END)
    builder.add_edge("EscalateTicket", END)
    
    return builder.compile()

# Global compiled graph
workflow = build_workflow()
