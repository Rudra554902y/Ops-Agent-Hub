from backend.graph.config import RESOLUTION_THRESHOLD

def route_after_validation(state) -> str:
    """
    Decide whether to resolve the ticket automatically or escalate to human review.
    """
    if isinstance(state, dict):
        status = state.get("status")
        confidence = state.get("resolution_confidence", 0.0) or 0.0
    else:
        status = getattr(state, "status", None)
        confidence = getattr(state, "resolution_confidence", 0.0) or 0.0

    if status == "resolved":
        return "resolve"
        
    if confidence >= RESOLUTION_THRESHOLD:
        return "resolve"
    return "escalate"
