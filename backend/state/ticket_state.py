from pydantic import BaseModel, Field
from typing import Optional, Literal, List, Any
from datetime import datetime

class TicketState(BaseModel):
    ticket_id: str
    thread_id: str
    raw_text: str
    title: str
    priority: str
    category: Optional[str] = None
    severity: Optional[str] = None
    triage_confidence: Optional[float] = None
    retrieved_documents: List[str] = Field(default_factory=list)
    retrieval_score: Optional[float] = None
    draft_response: Optional[str] = None
    resolution_confidence: Optional[float] = None
    validation_result: Optional[str] = None
    escalation_reason: Optional[str] = None
    status: Literal["processing", "waiting_human", "resolved"] = "processing"
    human_response: Optional[str] = None
    execution_trace: List[Dict[str, Any] if False else Any] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
