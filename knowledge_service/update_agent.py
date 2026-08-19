import logging
import os
from typing import Dict, Any, Optional
from datetime import datetime, UTC
from google import genai
from backend.config.settings import settings
from knowledge_service import knowledge_service

logger = logging.getLogger("KnowledgeUpdateAgent")

KNOWLEDGE_UPDATE_PROMPT_TEMPLATE = """You are the Knowledge Update Agent for the Ops Agent Hub support system.
Your responsibility is to extract a clear, structured, step-by-step technical resolution article from the human reviewer's manual resolution notes.

Human Reviewer Notes:
"{human_resolution}"

Ticket Metadata:
Ticket ID: {ticket_id}
Category: {category}

Instructions:
1. Synthesize the human reviewer's notes into a clean, professional support article.
2. Structure the output into two clear sections:
   - **Summary**: A concise description of the issue and resolution.
   - **Resolution Steps**: A numbered, logical sequence of steps required to fix the issue.
3. Keep the text clear, technical, and objective. Remove any casual banter or unrelated details.

Remember to return ONLY the generated article text. No conversational preamble or trailing explanation.
"""

class KnowledgeUpdateAgent:
    def __init__(self) -> None:
        logger.info("Initializing Knowledge Update Agent")
        self._client = None

    @property
    def client(self) -> genai.Client:
        if self._client is None:
            self._client = genai.Client(api_key=settings.gemini_api_key)
        return self._client

    def run(
        self,
        ticket_id: str,
        category: str,
        human_response: str,
        reviewer: str = "Human Reviewer",
        file_path: Optional[str] = None,
        filename: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executes the Knowledge Update Agent steps:
        1. Parse reviewer comments to extract clean step-by-step resolution steps.
        2. Insert cleaned resolution steps into ChromaDB via knowledge_service.
        3. Parse and upload optional attached source document (PDF, docx, etc.) if provided.
        4. Return generated document identifiers.
        """
        logger.info(f"Running Knowledge Update Agent for Ticket {ticket_id} (Category: {category})")
        
        # 1. Formulate clean resolution steps via Gemini
        extracted_solution = human_response
        if settings.gemini_api_key:
            try:
                prompt = KNOWLEDGE_UPDATE_PROMPT_TEMPLATE.format(
                    human_resolution=human_response,
                    ticket_id=ticket_id,
                    category=category
                )
                response = self.client.models.generate_content(
                    model=settings.gemini_model,
                    contents=prompt
                )
                if response.text and response.text.strip():
                    extracted_solution = response.text.strip()
                    logger.info("Successfully extracted clean resolution steps using Gemini")
            except Exception as e:
                logger.error(f"Failed to extract resolution steps via Gemini: {e}. Falling back to raw response.")
        else:
            logger.warning("GEMINI_API_KEY not configured. Saving raw response text.")

        # 2. Insert verified solution into ChromaDB
        metadata = {
            "category": category,
            "reviewer": reviewer,
            "created_at": datetime.now(UTC).isoformat()
        }
        
        solution_doc_id = knowledge_service.update_knowledge(
            ticket_id=ticket_id,
            title=f"Ticket Resolution {ticket_id}",
            solution=extracted_solution,
            metadata=metadata
        )

        # 3. Parse and insert optional file attachment
        uploaded_doc_id = None
        if file_path and os.path.exists(file_path):
            file_name = filename or os.path.basename(file_path)
            logger.info(f"Optional source document provided: {file_name}. Triggering ingestion.")
            try:
                with open(file_path, "rb") as f:
                    file_content = f.read()
                uploaded_doc_id = knowledge_service.upload_document(
                    file_content=file_content,
                    filename=file_name,
                    category=category,
                    description=f"Ticket Attachment: {ticket_id}",
                    uploaded_by=reviewer
                )
                logger.info(f"Attachment stored under document ID: {uploaded_doc_id}")
            except Exception as e:
                logger.error(f"Failed to ingest optional source document {file_name}: {e}")

        return {
            "solution_document_id": solution_doc_id,
            "uploaded_document_id": uploaded_doc_id,
            "extracted_solution": extracted_solution
        }
