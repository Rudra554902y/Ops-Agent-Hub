from backend.graph.config import RESOLUTION_THRESHOLD

def route_after_validation(state) -> str:
    """
    Decide whether to resolve the ticket automatically or escalate to human review.
    """
    # LangGraph state can be a dictionary or a Pydantic object depending on configuration
    if isinstance(state, dict):
        confidence = state.get("resolution_confidence", 0.0) or 0.0
    else:
        confidence = getattr(state, "resolution_confidence", 0.0) or 0.0
        
    if confidence >= RESOLUTION_THRESHOLD:
        return "resolve"
    return "escalate"
