from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
from pydantic import BaseModel
from typing import Optional, Dict, Any
from knowledge_service import knowledge_service

router = APIRouter()

class SearchRequest(BaseModel):
    query: str
    top_k: int = 5

class UpdateRequest(BaseModel):
    ticket_id: str
    title: str
    solution: str
    metadata: Dict[str, Any]

@router.post("/upload", status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    file: UploadFile = File(...),
    category: str = Form(...),
    description: str = Form(...)
):
    try:
        content = await file.read()
        doc_id = knowledge_service.upload_document(
            file_content=content,
            filename=file.filename,
            category=category,
            description=description
        )
        return {
            "status": "success",
            "document_id": doc_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload document: {e}")

@router.post("/search")
def search_knowledge(request: SearchRequest):
    try:
        results = knowledge_service.search_documents(
            query=request.query,
            top_k=request.top_k
        )
        # Check if we retrieved any documents
        if not results or not results.get("documents"):
            raise HTTPException(status_code=404, detail="No Documents Found")
        return results
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Knowledge search failed: {e}")

@router.post("/update")
def update_knowledge(request: UpdateRequest):
    try:
        doc_id = knowledge_service.update_knowledge(
            ticket_id=request.ticket_id,
            title=request.title,
            solution=request.solution,
            metadata=request.metadata
        )
        return {
            "status": "success",
            "document_id": doc_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Knowledge update failed: {e}")

@router.get("/document/{document_id}")
def get_document(document_id: str):
    doc = knowledge_service.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document Not Found")
    return doc

@router.get("/documents")
def list_documents():
    try:
        docs = knowledge_service.list_documents()
        return {"documents": docs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list documents: {e}")

@router.delete("/document/{document_id}")
def delete_document(document_id: str):
    res = knowledge_service.delete_document(document_id)
    if res.get("status") == "error":
        raise HTTPException(status_code=404, detail=res.get("message", "Document not found"))
    return res
