import logging
import json
from datetime import datetime, UTC
from google import genai
from google.genai import types
from typing import Literal
from pydantic import BaseModel, Field
from backend.config.settings import settings
from backend.state.ticket_state import TicketState
from backend.config.constants import (
    NODE_TRIAGE, NODE_KNOWLEDGE, NODE_ACTION, NODE_VALIDATION
)

logger = logging.getLogger("TriageAgent")

from agents.prompts import (
    TRIAGE_PROMPT_TEMPLATE,
    KNOWLEDGE_QUERY_PROMPT_TEMPLATE,
    ACTION_PROMPT_TEMPLATE,
    VALIDATION_PROMPT_TEMPLATE
)

class TriageOutput(BaseModel):
    category: str = Field(description="The category of the support request (e.g. VPN, Authentication, Access, Hardware, Network, Software, Database)")
    severity: str = Field(description="The severity level of the issue: high, medium, or low")
    confidence: float = Field(description="The confidence score of this triage decision between 0.0 and 1.0")

def triage_agent_node(state: TicketState) -> dict:
    if state.status == "resolved":
        return {}
    start_time = datetime.now(UTC)
    
    try:
        if not settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")
            
        client = genai.Client(api_key=settings.gemini_api_key)
        prompt = TRIAGE_PROMPT_TEMPLATE.format(raw_text=state.raw_text)
        
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=TriageOutput,
                temperature=0.0
            )
        )
        
        data = json.loads(response.text)
        category = data.get("category", "General")
        severity = data.get("severity", "medium")
        confidence = float(data.get("confidence", 0.0))
        run_status = "SUCCESS"
        message = f"Triage complete via Gemini: Category={category}, Severity={severity}, Confidence={confidence}"
        
    except Exception as e:
        logger.error(f"Triage agent execution failed: {e}")
        # Fallback values
        category = "General"
        severity = "medium"
        confidence = 0.0
        run_status = "FAILED"
        message = f"Triage failed: {e}"
        
    duration = int((datetime.now(UTC) - start_time).total_seconds() * 1000)
    
    trace_record = {
        "node": NODE_TRIAGE,
        "status": run_status,
        "time": start_time.isoformat(),
        "duration_ms": duration,
        "message": message
    }
    
    return {
        "category": category,
        "severity": severity,
        "triage_confidence": confidence,
        "execution_trace": state.execution_trace + [trace_record]
    }

class KnowledgeQueryOutput(BaseModel):
    query: str = Field(description="The formulated search query to search the knowledge base")

from local_mcp.tools.tools import search_knowledge_tool

def knowledge_agent_node(state: TicketState) -> dict:
    if state.status == "resolved":
        return {}
    start_time = datetime.now(UTC)
    
    # Formulate search query using Gemini
    try:
        if not settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")
            
        client = genai.Client(api_key=settings.gemini_api_key)
        prompt = KNOWLEDGE_QUERY_PROMPT_TEMPLATE.format(
            title=state.title,
            category=state.category or "General",
            raw_text=state.raw_text
        )
        
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=KnowledgeQueryOutput,
                temperature=0.0
            )
        )
        
        data = json.loads(response.text)
        search_query = data.get("query", state.title)
        query_status = "SUCCESS"
        query_message = f"Query formulated: '{search_query}'"
    except Exception as e:
        logger.error(f"Knowledge Agent query formulation failed: {e}")
        # Fallback to ticket title
        search_query = state.title or state.raw_text[:100]
        query_status = "FAILED"
        query_message = f"Query formulation failed: {e}. Fallback: '{search_query}'"

    # Call the Knowledge Service through the project's MCP search tool
    retrieved_docs = []
    retrieval_score = 0.0
    run_status = "SUCCESS"
    
    try:
        logger.info(f"Knowledge Agent invoking search_knowledge_tool with query: '{search_query}'")
        documents = search_knowledge_tool(query=search_query)
        
        if documents:
            # Extract document content strings
            retrieved_docs = [doc.get("content", "") for doc in documents if doc.get("content")]
            # Compute retrieval score (maximum similarity score of retrieved documents)
            scores = [float(doc.get("score", 0.0)) for doc in documents if "score" in doc]
            if scores:
                retrieval_score = max(scores)
            
            message = f"{len(retrieved_docs)} documents retrieved through MCP. Max score: {retrieval_score:.2f}."
        else:
            message = "No matching documents found in knowledge base."
            run_status = "SUCCESS" # Empty results is a valid run
            
    except Exception as e:
        logger.error(f"MCP tool invocation failed inside Knowledge Agent: {e}")
        run_status = "FAILED"
        message = f"MCP search failed: {e}"
        
    duration = int((datetime.now(UTC) - start_time).total_seconds() * 1000)
    
    trace_record = {
        "node": NODE_KNOWLEDGE,
        "status": run_status,
        "time": start_time.isoformat(),
        "duration_ms": duration,
        "message": f"{query_message} | {message}"
    }
    
    return {
        "retrieved_documents": retrieved_docs,
        "retrieval_score": retrieval_score,
        "execution_trace": state.execution_trace + [trace_record]
    }

class ActionOutput(BaseModel):
    draft_response: str = Field(description="The grounded draft resolution response based on retrieved documents")
    resolution_confidence: float = Field(description="The resolution confidence score as a float between 0.0 and 1.0")

def action_agent_node(state: TicketState) -> dict:
    if state.status == "resolved":
        return {}
    start_time = datetime.now(UTC)
    
    # Format retrieved documents list to string
    if state.retrieved_documents:
        docs_text = "\n---\n".join([f"Document [{idx+1}]:\n{doc}" for idx, doc in enumerate(state.retrieved_documents)])
    else:
        docs_text = "[No documents retrieved]"

    try:
        if not settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")
            
        client = genai.Client(api_key=settings.gemini_api_key)
        prompt = ACTION_PROMPT_TEMPLATE.format(
            title=state.title,
            category=state.category or "General",
            raw_text=state.raw_text,
            retrieved_documents_text=docs_text
        )
        
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=ActionOutput,
                temperature=0.0
            )
        )
        
        data = json.loads(response.text)
        draft_response = data.get("draft_response", "")
        resolution_confidence = float(data.get("resolution_confidence", 0.0))
        run_status = "SUCCESS"
        message = f"Draft response generated. Confidence: {resolution_confidence:.2f}"
    except Exception as e:
        logger.error(f"Action Agent execution failed: {e}")
        draft_response = "Error: Failed to generate draft response using Gemini."
        resolution_confidence = 0.0
        run_status = "FAILED"
        message = f"Action failed: {e}"
        
    duration = int((datetime.now(UTC) - start_time).total_seconds() * 1000)
    
    trace_record = {
        "node": NODE_ACTION,
        "status": run_status,
        "time": start_time.isoformat(),
        "duration_ms": duration,
        "message": message
    }
    
    return {
        "draft_response": draft_response,
        "resolution_confidence": resolution_confidence,
        "execution_trace": state.execution_trace + [trace_record]
    }

class ValidationOutput(BaseModel):
    decision: Literal["Resolve", "Escalate"] = Field(description="The validation decision: 'Resolve' to close ticket automatically, 'Escalate' to request human review")
    reason: str = Field(description="The justification or reason for this validation decision")

def validation_agent_node(state: TicketState) -> dict:
    if state.status == "resolved":
        return {}
    start_time = datetime.now(UTC)
    
    try:
        if not settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")
            
        client = genai.Client(api_key=settings.gemini_api_key)
        prompt = VALIDATION_PROMPT_TEMPLATE.format(
            retrival_score=state.retrieval_score or 0.0, # Wait! Blueprint spelling is retrieved_documents but here we formatted with retrival_score. Let's make sure template keys match!
            retrieval_score=state.retrieval_score or 0.0,
            resolution_confidence=state.resolution_confidence or 0.0,
            draft_response=state.draft_response or ""
        )
        
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=ValidationOutput,
                temperature=0.0
            )
        )
        
        data = json.loads(response.text)
        decision = data.get("decision", "Escalate")
        reason = data.get("reason", "Fallback escalation due to validation error")
        run_status = "SUCCESS"
        message = f"Validation complete: Decision={decision}, Reason={reason}"
    except Exception as e:
        logger.error(f"Validation Agent execution failed: {e}")
        decision = "Escalate"
        reason = f"Validation failed: {e}"
        run_status = "FAILED"
        message = f"Validation node run failed: {e}"
        
    duration = int((datetime.now(UTC) - start_time).total_seconds() * 1000)
    
    trace_record = {
        "node": NODE_VALIDATION,
        "status": run_status,
        "time": start_time.isoformat(),
        "duration_ms": duration,
        "message": message
    }
    
    return {
        "validation_result": decision,
        "escalation_reason": reason,
        "execution_trace": state.execution_trace + [trace_record]
    }
