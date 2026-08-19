from backend.graph.config import RESOLUTION_THRESHOLD

def route_after_validation(state) -> str:
    """
    Decide whether to resolve the ticket automatically or escalate to human review.
    """
    if isinstance(state, dict):
        status = state.get("status")
        confidence = state.get("resolution_confidence", 0.0) or 0.0
        val_result = state.get("validation_result", "")
    else:
        status = getattr(state, "status", None)
        confidence = getattr(state, "resolution_confidence", 0.0) or 0.0
        val_result = getattr(state, "validation_result", "")

    if status == "resolved":
        return "resolve"
        
    if str(val_result).strip().lower() == "resolve" or confidence >= 0.70:
        return "resolve"
    return "escalate"

