import logging
import json
import re
from datetime import datetime, UTC
from typing import Literal, Optional
from pydantic import BaseModel, Field
from openai import OpenAI
from backend.config.settings import settings
from backend.state.ticket_state import TicketState
from backend.config.constants import (
    NODE_TRIAGE, NODE_KNOWLEDGE, NODE_ACTION, NODE_VALIDATION
)

logger = logging.getLogger("WorkflowNodes")

from agents.prompts import (
    TRIAGE_PROMPT_TEMPLATE,
    KNOWLEDGE_QUERY_PROMPT_TEMPLATE,
    ACTION_PROMPT_TEMPLATE,
    VALIDATION_PROMPT_TEMPLATE
)

def get_llm_client() -> OpenAI:
    api_key = settings.active_llm_api_key
    if not api_key or api_key.startswith("your_"):
        raise ValueError("GROQ_API_KEY (or GROK_API_KEY) is not configured in .env file.")
    return OpenAI(api_key=api_key, base_url=settings.active_llm_base_url)

def clean_json_response(text: str) -> dict:
    """Extract and parse JSON from response text even if surrounded by markdown code blocks or conversational text."""
    if not text:
        return {}
    cleaned = text.strip()
    if not cleaned:
        return {}

    # 1. Try direct parse first
    try:
        return json.loads(cleaned, strict=False)
    except Exception:
        pass

    # 2. Extract content from markdown code block if present
    code_block_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if code_block_match:
        try:
            return json.loads(code_block_match.group(1), strict=False)
        except Exception:
            pass

    # 3. Extract outermost JSON object { ... }
    start_idx = cleaned.find("{")
    end_idx = cleaned.rfind("}")
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        candidate = cleaned[start_idx:end_idx+1]
        try:
            return json.loads(candidate, strict=False)
        except Exception:
            # Try cleaning trailing commas
            cleaned_candidate = re.sub(r",\s*([\}\]])", r"\1", candidate)
            try:
                return json.loads(cleaned_candidate, strict=False)
            except Exception:
                pass

    # 4. Final attempt with regex
    match = re.search(r"(\{.*\})", cleaned, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1).strip(), strict=False)
        except Exception:
            pass

    try:
        return json.loads(cleaned, strict=False)
    except Exception:
        logger.warning(f"Could not parse JSON from response text: {text[:200]}")
        return {}


class TriageOutput(BaseModel):
    category: str = Field(description="The category of the support request (e.g. VPN, Authentication, Access, Hardware, Network, Software, Database)")
    severity: str = Field(description="The severity level of the issue: high, medium, or low")
    confidence: float = Field(description="The confidence score of this triage decision between 0.0 and 1.0")

def triage_agent_node(state: TicketState) -> dict:
    if state.status == "resolved":
        return {}
    start_time = datetime.now(UTC)
    
    try:
        client = get_llm_client()
        prompt = (
            f"{TRIAGE_PROMPT_TEMPLATE.format(raw_text=state.raw_text)}\n\n"
            f"Expected JSON format:\n"
            f'{{"category": "string", "severity": "low|medium|high", "confidence": float}}'
        )
        
        response = client.chat.completions.create(
            model=settings.active_llm_model,
            messages=[
                {"role": "system", "content": "You are an IT Ops Triage Agent. Always respond with a valid JSON object matching the requested schema."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.0
        )
        
        res_text = response.choices[0].message.content or "{}"
        data = clean_json_response(res_text)
        category = data.get("category", "General")
        severity = data.get("severity", "medium")
        confidence = float(data.get("confidence", 0.0))
        run_status = "SUCCESS"
        message = f"Triage complete via {settings.active_llm_model}: Category={category}, Severity={severity}, Confidence={confidence}"
        
    except Exception as e:
        logger.error(f"Triage agent execution failed: {e}")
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
    
    # Formulate search query using LLM
    try:
        client = get_llm_client()
        prompt = (
            f"{KNOWLEDGE_QUERY_PROMPT_TEMPLATE.format(title=state.title, category=state.category or 'General', raw_text=state.raw_text)}\n\n"
            f"Expected JSON format:\n"
            f'{{"query": "string"}}'
        )
        
        response = client.chat.completions.create(
            model=settings.active_llm_model,
            messages=[
                {"role": "system", "content": "You are a Knowledge Search Formulation Agent. Always respond with a valid JSON object matching the requested schema."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.0
        )
        
        res_text = response.choices[0].message.content or "{}"
        data = clean_json_response(res_text)
        search_query = data.get("query", state.title)
        query_status = "SUCCESS"
        query_message = f"Query formulated: '{search_query}'"
    except Exception as e:
        logger.error(f"Knowledge Agent query formulation failed: {e}")
        search_query = state.title or state.raw_text[:100]
        query_status = "FAILED"
        query_message = f"Query formulation failed: {e}. Fallback: '{search_query}'"

    # Call the Knowledge Service through MCP tool
    retrieved_docs = []
    retrieval_score = 0.0
    run_status = "SUCCESS"
    
    try:
        logger.info(f"Knowledge Agent invoking search_knowledge_tool with query: '{search_query}'")
        documents = search_knowledge_tool(query=search_query)
        
        if documents:
            retrieved_docs = [doc.get("content", "") for doc in documents if doc.get("content")]
            scores = [float(doc.get("score", 0.0)) for doc in documents if "score" in doc]
            if scores:
                retrieval_score = max(scores)
            
            message = f"{len(retrieved_docs)} documents retrieved through MCP. Max score: {retrieval_score:.2f}."
        else:
            message = "No matching documents found in knowledge base."
            run_status = "SUCCESS"
            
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
    
    if state.retrieved_documents:
        docs_text = "\n---\n".join([f"Document [{idx+1}]:\n{doc}" for idx, doc in enumerate(state.retrieved_documents)])
    else:
        docs_text = "[No documents retrieved]"

    try:
        client = get_llm_client()
        prompt = (
            f"{ACTION_PROMPT_TEMPLATE.format(title=state.title, category=state.category or 'General', raw_text=state.raw_text, retrieved_documents_text=docs_text)}\n\n"
            f"Expected JSON format:\n"
            f'{{"draft_response": "string", "resolution_confidence": float}}'
        )
        
        response = client.chat.completions.create(
            model=settings.active_llm_model,
            messages=[
                {"role": "system", "content": "You are an IT Support Action Agent. Always respond with a valid JSON object matching the requested schema."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.0
        )
        
        res_text = response.choices[0].message.content or "{}"
        data = clean_json_response(res_text)
        draft_response = data.get("draft_response", "")
        resolution_confidence = float(data.get("resolution_confidence", 0.0))
        run_status = "SUCCESS"
        message = f"Draft response generated. Confidence: {resolution_confidence:.2f}"
    except Exception as e:
        logger.error(f"Action Agent execution failed: {e}")
        draft_response = f"Error: Failed to generate draft response using {settings.active_llm_model} API: {e}"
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
        client = get_llm_client()
        prompt = (
            f"{VALIDATION_PROMPT_TEMPLATE.format(retrieval_score=state.retrieval_score or 0.0, resolution_confidence=state.resolution_confidence or 0.0, draft_response=state.draft_response or '')}\n\n"
            f"Expected JSON format:\n"
            f'{{"decision": "Resolve" | "Escalate", "reason": "string"}}'
        )
        
        response = client.chat.completions.create(
            model=settings.active_llm_model,
            messages=[
                {"role": "system", "content": "You are an IT Quality Validation Agent. Always respond with a valid JSON object matching the requested schema."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.0
        )
        
        res_text = response.choices[0].message.content or "{}"
        data = clean_json_response(res_text)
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
