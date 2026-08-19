import os
import uuid
import base64
import tempfile
import logging
import mimetypes
import fitz  # PyMuPDF
import docx2txt
import pandas as pd
from pptx import Presentation
from typing import List, Dict, Any, Optional
from datetime import datetime
import chromadb
import chromadb.utils.embedding_functions as ef
from openai import OpenAI
from backend.config.settings import settings

logger = logging.getLogger("KnowledgeService")

# ==========================================
# 1. Local ONNX Embedding Service (all-MiniLM-L6-v2)
# ==========================================
class EmbeddingService:
    def __init__(self) -> None:
        self._fn = None

    @property
    def fn(self):
        if self._fn is None:
            logger.info("Initializing Local ONNX Embedding Service (all-MiniLM-L6-v2)")
            self._fn = ef.DefaultEmbeddingFunction()
        return self._fn

    def embed_query(self, text: str) -> List[float]:
        try:
            embs = self.fn([text])
            return embs[0]
        except Exception as e:
            logger.warning(f"Embedding failed: {e}. Returning dummy query embedding.")
            return [0.0] * 384

    def embed_queries(self, texts: List[str]) -> List[List[float]]:
        try:
            return self.fn(texts)
        except Exception as e:
            logger.warning(f"Batch embedding failed: {e}. Returning dummy queries embeddings.")
            return [[0.0] * 384 for _ in texts]

embedding_service = EmbeddingService()


# ==========================================
# 2. Document Loader & Parser (Grok Vision OCR integration)
# ==========================================
class DocumentLoader:
    def load_document(self, file_path: str, filename: str) -> List[Dict[str, Any]]:
        ext = os.path.splitext(file_path)[1].lower().replace(".", "")
        logger.info(f"Parsing document: {filename} (extension: {ext})")

        if ext == "pdf":
            return self._load_pdf(file_path, filename)
        elif ext in ["png", "jpg", "jpeg", "webp"]:
            return self._load_image(file_path, filename)
        elif ext == "docx":
            return self._load_docx(file_path, filename)
        elif ext in ["xlsx", "xls", "csv"]:
            return self._load_spreadsheet(file_path, filename, ext)
        elif ext == "pptx":
            return self._load_pptx(file_path, filename)
        else:
            return self._load_text(file_path, filename)

    def _get_llm_client(self) -> Optional[OpenAI]:
        api_key = settings.active_llm_api_key
        if not api_key or api_key.startswith("your_"):
            logger.warning("LLM API key not configured. Skipping Vision/OCR description.")
            return None
        return OpenAI(api_key=api_key, base_url=settings.active_llm_base_url)

    def _get_vision_model(self) -> str:
        if settings.groq_api_key:
            return settings.groq_vision_model
        return "grok-2-vision-1212"

    def _load_pdf(self, file_path: str, filename: str) -> List[Dict[str, Any]]:
        documents = []
        doc = fitz.open(file_path)
        llm_client = self._get_llm_client()

        for page_idx in range(len(doc)):
            page = doc[page_idx]
            page_num = page_idx + 1
            text = page.get_text()

            # If page text content is very sparse, treat as scanned and run Vision OCR
            if len(text.strip()) < 100 and llm_client:
                logger.info(f"Page {page_num} of {filename} appears scanned. Running Vision OCR.")
                try:
                    pix = page.get_pixmap(dpi=150)
                    img_bytes = pix.tobytes("png")
                    b64_img = base64.b64encode(img_bytes).decode("utf-8")
                    vision_model = self._get_vision_model()
                    
                    response = llm_client.chat.completions.create(
                        model=vision_model,
                        messages=[
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": "Perform OCR on this scanned document page. Extract and transcribe all text verbatim. If there are charts or diagrams, describe them in detail. Do not add conversational intro/outro."},
                                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64_img}"}}
                                ]
                            }
                        ]
                    )
                    ocr_text = response.choices[0].message.content or ""
                    combined_content = f"Page {page_num} (OCR Extracted):\n{ocr_text}"
                    documents.append({
                        "content": combined_content,
                        "metadata": {
                            "filename": filename,
                            "page_number": page_num,
                            "chunk_type": "ocr"
                        }
                    })
                except Exception as e:
                    logger.error(f"Vision OCR failed for page {page_num} of {filename}: {e}")
                    documents.append({
                        "content": text,
                        "metadata": {
                            "filename": filename,
                            "page_number": page_num,
                            "chunk_type": "text"
                        }
                    })
            else:
                documents.append({
                    "content": text,
                    "metadata": {
                        "filename": filename,
                        "page_number": page_num,
                        "chunk_type": "text"
                    }
                })
        doc.close()
        return documents

    def _load_image(self, file_path: str, filename: str) -> List[Dict[str, Any]]:
        llm_client = self._get_llm_client()
        if not llm_client:
            return [{
                "content": f"[Image document {filename} - Vision description unavailable: API key missing]",
                "metadata": {"filename": filename, "page_number": 1, "chunk_type": "image"}
            }]

        logger.info(f"Describing image {filename} with Vision model.")
        mime_type, _ = mimetypes.guess_type(file_path)
        if not mime_type:
            mime_type = "image/png"

        try:
            with open(file_path, "rb") as f:
                img_bytes = f.read()
            b64_img = base64.b64encode(img_bytes).decode("utf-8")
            vision_model = self._get_vision_model()

            response = llm_client.chat.completions.create(
                model=vision_model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Describe this image in detail. Extract any readable text verbatim. Detail any diagrams, tables, charts, or structural information. Do not add conversational intro/outro."},
                            {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64_img}"}}
                        ]
                    }
                ]
            )
            desc_text = response.choices[0].message.content or ""
            return [{
                "content": f"Image File: {filename}\nVision Analysis:\n{desc_text}",
                "metadata": {"filename": filename, "page_number": 1, "chunk_type": "image_description"}
            }]
        except Exception as e:
            logger.error(f"Vision Image description failed for {filename}: {e}")
            return [{
                "content": f"[Image file {filename} parsing failed: {e}]",
                "metadata": {"filename": filename, "page_number": 1, "chunk_type": "image_failed"}
            }]

    def _load_docx(self, file_path: str, filename: str) -> List[Dict[str, Any]]:
        text = docx2txt.process(file_path)
        return [{
            "content": text,
            "metadata": {"filename": filename, "page_number": 1, "chunk_type": "text"}
        }]

    def _load_spreadsheet(self, file_path: str, filename: str, ext: str) -> List[Dict[str, Any]]:
        chunks = []
        if ext == "csv":
            df = pd.read_csv(file_path)
            sheets = {"Data": df}
        else:
            sheets = pd.read_excel(file_path, sheet_name=None)

        for sheet_name, df in sheets.items():
            rows_text = []
            columns = df.columns.tolist()
            for idx, row in df.iterrows():
                row_items = [f"{col}: {row[col]}" for col in columns if pd.notna(row[col])]
                rows_text.append(f"Row {idx+1}: " + " | ".join(row_items))

            sheet_content = f"Sheet: {sheet_name}\n" + "\n".join(rows_text)
            chunks.append({
                "content": sheet_content,
                "metadata": {"filename": filename, "page_number": 1, "chunk_type": "text"}
            })
        return chunks

    def _load_pptx(self, file_path: str, filename: str) -> List[Dict[str, Any]]:
        documents = []
        prs = Presentation(file_path)
        for idx, slide in enumerate(prs.slides):
            slide_text = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_text.append(shape.text.strip())

            slide_content = f"Slide {idx+1}:\n" + "\n".join(slide_text)
            documents.append({
                "content": slide_content,
                "metadata": {"filename": filename, "page_number": idx + 1, "chunk_type": "text"}
            })
        return documents

    def _load_text(self, file_path: str, filename: str) -> List[Dict[str, Any]]:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        return [{
            "content": text,
            "metadata": {"filename": filename, "page_number": 1, "chunk_type": "text"}
        }]

document_loader = DocumentLoader()


# ==========================================
# 3. Recursive Character Splitter
# ==========================================
from langchain_text_splitters import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=100,
    length_function=len
)


# ==========================================
# 4. Knowledge Service (Python Service Layer only)
# ==========================================
class KnowledgeService:
    def __init__(self) -> None:
        self._client = None
        self._collection = None

    @property
    def client(self) -> chromadb.PersistentClient:
        if self._client is None:
            logger.info(f"Initializing ChromaDB persistent store at: {settings.chroma_persist_dir}")
            self._client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
        return self._client

    @property
    def collection(self):
        if self._collection is None:
            self._collection = self.client.get_or_create_collection(
                name=settings.collection_name,
                embedding_function=embedding_service.fn
            )
        return self._collection

    def upload_document(
        self,
        file_content: bytes,
        filename: str,
        category: str,
        description: str,
        uploaded_by: str = "admin"
    ) -> str:
        document_id = f"DOC-{uuid.uuid4().hex[:8].upper()}"
        logger.info(f"Uploading new document: {filename} -> ID: {document_id}")

        suffix = os.path.splitext(filename)[1]
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(file_content)
            temp_path = temp_file.name

        try:
            pages = document_loader.load_document(temp_path, filename)

            chunks_to_add = []
            metadatas_to_add = []
            ids_to_add = []

            chunk_idx = 0
            for page in pages:
                content = page["content"]
                page_num = page["metadata"]["page_number"]
                chunk_type = page["metadata"]["chunk_type"]

                sub_chunks = splitter.split_text(content)
                for sc in sub_chunks:
                    if sc.strip():
                        chunks_to_add.append(sc)
                        ids_to_add.append(f"chunk_{document_id}_{chunk_idx}")
                        metadatas_to_add.append({
                            "document_id": document_id,
                            "title": filename,
                            "category": category,
                            "source": filename,
                            "uploaded_by": uploaded_by,
                            "created_at": datetime.utcnow().isoformat(),
                            "verified": True,
                            "description": description,
                            "page": int(page_num),
                            "chunk_id": f"CH-{chunk_idx + 1}",
                            "chunk_type": chunk_type
                        })
                        chunk_idx += 1

            if chunks_to_add:
                for meta in metadatas_to_add:
                    meta["chunk_count"] = len(chunks_to_add)

                embeddings = embedding_service.embed_queries(chunks_to_add)
                
                self.collection.add(
                    ids=ids_to_add,
                    embeddings=embeddings,
                    metadatas=metadatas_to_add,
                    documents=chunks_to_add
                )
                logger.info(f"Successfully indexed {len(chunks_to_add)} chunks for document {document_id}")
            else:
                logger.warning(f"No text extracted from document: {filename}")

        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

        return document_id

    def search_documents(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        logger.info(f"Querying knowledge base: '{query}' (top_k: {top_k})")
        
        query_emb = embedding_service.embed_query(query)
        results = self.collection.query(
            query_embeddings=[query_emb],
            n_results=top_k
        )

        formatted_docs = []
        max_score = 0.0

        if results and "documents" in results and results["documents"] and len(results["documents"][0]) > 0:
            docs = results["documents"][0]
            metadatas = results["metadatas"][0]
            distances = results["distances"][0] if "distances" in results else [0.0] * len(docs)

            for idx in range(len(docs)):
                distance = distances[idx]
                score = max(0.0, min(1.0, 1.0 - (distance / 2.0)))
                max_score = max(max_score, score)

                meta = metadatas[idx]
                formatted_docs.append({
                    "document_id": meta.get("document_id", ""),
                    "title": meta.get("title", ""),
                    "content": docs[idx],
                    "score": round(score, 2),
                    "source": meta.get("source", ""),
                    "page": meta.get("page", 1)
                })

        return {
            "documents": formatted_docs,
            "retrieval_score": round(max_score, 2)
        }

    def update_knowledge(self, ticket_id: str, title: str, solution: str, metadata: Dict[str, Any]) -> str:
        document_id = f"DOC-SOL-{uuid.uuid4().hex[:6].upper()}"
        logger.info(f"Inserting verified human solution for ticket {ticket_id} as document {document_id}")

        sub_chunks = splitter.split_text(solution)
        chunks_to_add = []
        metadatas_to_add = []
        ids_to_add = []

        for idx, sc in enumerate(sub_chunks):
            if sc.strip():
                chunks_to_add.append(sc)
                ids_to_add.append(f"chunk_{document_id}_{idx}")
                metadatas_to_add.append({
                    "document_id": document_id,
                    "title": f"Verified Solution: {title}",
                    "category": metadata.get("category", "General"),
                    "source": f"Ticket {ticket_id}",
                    "uploaded_by": metadata.get("reviewer", "Human"),
                    "created_at": datetime.utcnow().isoformat(),
                    "verified": True,
                    "description": f"Verified solution from Ticket ID {ticket_id}",
                    "page": 1,
                    "chunk_id": f"CH-{idx + 1}",
                    "chunk_type": "solution"
                })

        if chunks_to_add:
            for meta in metadatas_to_add:
                meta["chunk_count"] = len(chunks_to_add)

            embeddings = embedding_service.embed_queries(chunks_to_add)
            self.collection.add(
                ids=ids_to_add,
                embeddings=embeddings,
                metadatas=metadatas_to_add,
                documents=chunks_to_add
            )
            logger.info(f"Stored {len(chunks_to_add)} verified chunks under document ID {document_id}")
        
        return document_id

    def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        logger.info(f"Retrieving details for document {document_id}")
        
        results = self.collection.get(
            where={"document_id": document_id}
        )

        if not results or not results["ids"]:
            logger.warning(f"Document {document_id} not found in ChromaDB")
            return None

        metadatas = results["metadatas"]
        docs = results["documents"]
        ids = results["ids"]

        first_meta = metadatas[0]
        chunks = []
        
        sorted_indices = sorted(
            range(len(ids)), 
            key=lambda idx: int(metadatas[idx].get("chunk_id", "CH-1").replace("CH-", ""))
        )

        for idx in sorted_indices:
            meta = metadatas[idx]
            chunks.append({
                "chunk_id": meta.get("chunk_id", ""),
                "page": meta.get("page", 1),
                "content": docs[idx]
            })

        return {
            "document_id": document_id,
            "title": first_meta.get("title", ""),
            "category": first_meta.get("category", ""),
            "source": first_meta.get("source", ""),
            "uploaded_by": first_meta.get("uploaded_by", ""),
            "created_at": first_meta.get("created_at", ""),
            "verified": first_meta.get("verified", True),
            "chunks": chunks
        }

    def list_documents(self) -> List[Dict[str, Any]]:
        logger.info("Listing all indexed documents")
        
        results = self.collection.get()
        if not results or not results["ids"]:
            return []

        docs_metadata = {}
        for meta in results["metadatas"]:
            doc_id = meta.get("document_id")
            if not doc_id:
                continue
            
            if doc_id not in docs_metadata:
                docs_metadata[doc_id] = {
                    "document_id": doc_id,
                    "title": meta.get("title", ""),
                    "category": meta.get("category", ""),
                    "verified": meta.get("verified", True),
                    "chunk_count": meta.get("chunk_count", 1),
                    "created_at": meta.get("created_at", "")
                }
        
        return list(docs_metadata.values())

    def delete_document(self, document_id: str) -> Dict[str, Any]:
        logger.info(f"Deleting document {document_id} and all its chunks")
        
        results = self.collection.get(
            where={"document_id": document_id}
        )
        
        if not results or not results["ids"]:
            return {
                "status": "error",
                "message": "Document not found"
            }

        deleted_chunks = len(results["ids"])
        
        self.collection.delete(
            where={"document_id": document_id}
        )
        
        return {
            "status": "success",
            "deleted_document": document_id,
            "deleted_chunks": deleted_chunks
        }

# Global service instance
knowledge_service = KnowledgeService()
