import os
import uuid
import tempfile
import logging
import mimetypes
import fitz  # PyMuPDF
import docx2txt
import pandas as pd
from pptx import Presentation
from typing import List, Dict, Any, Optional
from datetime import datetime
from sentence_transformers import SentenceTransformer
import chromadb

from google import genai
from google.genai import types
from backend.config.settings import settings

logger = logging.getLogger("KnowledgeService")

# ==========================================
# 1. Embedding Service (Local SentenceTransformer)
# ==========================================
class EmbeddingService:
    def __init__(self) -> None:
        logger.info(f"Loading SentenceTransformer model: {settings.embedding_model}")
        self.model = SentenceTransformer(settings.embedding_model)

    def embed_query(self, text: str) -> List[float]:
        return self.model.encode([text])[0].tolist()

    def embed_queries(self, texts: List[str]) -> List[List[float]]:
        return self.model.encode(texts).tolist()

embedding_service = EmbeddingService()


# ==========================================
# 2. Document Loader & Parser (Gemini OCR/Vision integration)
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

    def _get_gemini_client(self) -> Optional[genai.Client]:
        if not settings.gemini_api_key:
            logger.warning("GEMINI_API_KEY not configured. Skipping Gemini OCR/Vision description.")
            return None
        return genai.Client(api_key=settings.gemini_api_key)

    def _load_pdf(self, file_path: str, filename: str) -> List[Dict[str, Any]]:
        documents = []
        doc = fitz.open(file_path)
        gemini_client = self._get_gemini_client()

        for page_idx in range(len(doc)):
            page = doc[page_idx]
            page_num = page_idx + 1
            text = page.get_text()

            # If page text content is very sparse, treat as scanned and run Gemini Vision OCR
            if len(text.strip()) < 100 and gemini_client:
                logger.info(f"Page {page_num} of {filename} appears scanned. Running Gemini OCR.")
                try:
                    pix = page.get_pixmap(dpi=150)
                    img_bytes = pix.tobytes("png")
                    
                    response = gemini_client.models.generate_content(
                        model=settings.gemini_model,
                        contents=[
                            types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
                            "Perform OCR on this scanned document page. Extract and transcribe all text verbatim. "
                            "If there are charts or diagrams, describe them in detail. Do not add conversational intro/outro."
                        ]
                    )
                    ocr_text = response.text or ""
                    combined_content = f"Page {page_num} (Gemini OCR Extracted):\n{ocr_text}"
                    documents.append({
                        "content": combined_content,
                        "metadata": {
                            "filename": filename,
                            "page_number": page_num,
                            "chunk_type": "ocr"
                        }
                    })
                except Exception as e:
                    logger.error(f"Gemini OCR failed for page {page_num} of {filename}: {e}")
                    # Fallback to whatever text PyMuPDF found
                    documents.append({
                        "content": text,
                        "metadata": {
                            "filename": filename,
                            "page_number": page_num,
                            "chunk_type": "text"
                        }
                    })
            else:
                # Digital text page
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
        gemini_client = self._get_gemini_client()
        if not gemini_client:
            return [{
                "content": f"[Image document {filename} - Gemini description unavailable: API key missing]",
                "metadata": {"filename": filename, "page_number": 1, "chunk_type": "image"}
            }]

        logger.info(f"Describing image {filename} with Gemini Vision.")
        mime_type, _ = mimetypes.guess_type(file_path)
        if not mime_type:
            mime_type = "image/png"

        try:
            with open(file_path, "rb") as f:
                img_bytes = f.read()

            response = gemini_client.models.generate_content(
                model=settings.gemini_model,
                contents=[
                    types.Part.from_bytes(data=img_bytes, mime_type=mime_type),
                    "Describe this image in detail. Extract any readable text verbatim. "
                    "Detail any diagrams, tables, charts, or structural information. Do not add conversational intro/outro."
                ]
            )
            desc_text = response.text or ""
            return [{
                "content": f"Image File: {filename}\nGemini Analysis:\n{desc_text}",
                "metadata": {"filename": filename, "page_number": 1, "chunk_type": "image_description"}
            }]
        except Exception as e:
            logger.error(f"Gemini Image description failed for {filename}: {e}")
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
# 3. Simple Recursive Character Splitter
# ==========================================
class RecursiveTextSplitter:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 100) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split_text(self, text: str) -> List[str]:
        if len(text) <= self.chunk_size:
            return [text]
        
        # Simple splitting logic
        separators = ["\n\n", "\n", ". ", " ", ""]
        final_chunks = []
        
        def _split(t: str, seps: List[str]) -> None:
            if len(t) <= self.chunk_size or not seps:
                if t.strip():
                    final_chunks.append(t.strip())
                return
            
            sep = seps[0]
            parts = t.split(sep)
            current_chunk = ""
            
            for part in parts:
                if current_chunk and len(current_chunk) + len(sep) + len(part) > self.chunk_size:
                    final_chunks.append(current_chunk.strip())
                    # Overlap handling
                    overlap_start = max(0, len(current_chunk) - self.chunk_overlap)
                    current_chunk = current_chunk[overlap_start:] + sep + part
                else:
                    if current_chunk:
                        current_chunk += sep + part
                    else:
                        current_chunk = part
            
            if current_chunk.strip():
                final_chunks.append(current_chunk.strip())
                
        _split(text, separators)
        return final_chunks

splitter = RecursiveTextSplitter()


# ==========================================
# 4. Knowledge Service (Python Service Layer only)
# ==========================================
class KnowledgeService:
    def __init__(self) -> None:
        logger.info(f"Initializing ChromaDB persistent store at: {settings.chroma_persist_dir}")
        self.client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
        self.collection = self.client.get_or_create_collection(name=settings.collection_name)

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

        # Write content to a temp file to parse it
        suffix = os.path.splitext(filename)[1]
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(file_content)
            temp_path = temp_file.name

        try:
            # Parse document pages
            pages = document_loader.load_document(temp_path, filename)

            # Split pages into chunks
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
                        # Store ALL metadata directly inside ChromaDB chunk metadata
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
                # Add total chunk count to each metadata entry
                for meta in metadatas_to_add:
                    meta["chunk_count"] = len(chunks_to_add)

                # Generate embeddings
                embeddings = embedding_service.embed_queries(chunks_to_add)
                
                # Write directly to ChromaDB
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
            # Clean up temp file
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
                # Convert distance to similarity score: similarity = 1 / (1 + distance) or simple 1 - distance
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

        # Return in exactly the format expected by section 6.3 of blueprint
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
        
        # ChromaDB query where document_id matches
        results = self.collection.get(
            where={"document_id": document_id}
        )

        if not results or not results["ids"]:
            logger.warning(f"Document {document_id} not found in ChromaDB")
            return None

        # Build chunks list and extract metadata
        metadatas = results["metadatas"]
        docs = results["documents"]
        ids = results["ids"]

        first_meta = metadatas[0]
        chunks = []
        
        # Sort by chunk_id numerically to display them in sequence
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

        # Match section 6.9 response schema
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
        
        # Fetch everything in the collection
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
        
        # First verify it exists and get chunk count
        results = self.collection.get(
            where={"document_id": document_id}
        )
        
        if not results or not results["ids"]:
            return {
                "status": "error",
                "message": "Document not found"
            }

        deleted_chunks = len(results["ids"])
        
        # Delete from ChromaDB
        self.collection.delete(
            where={"document_id": document_id}
        )
        
        # Match section 6.11 response schema
        return {
            "status": "success",
            "deleted_document": document_id,
            "deleted_chunks": deleted_chunks
        }

# Global service instance
knowledge_service = KnowledgeService()
