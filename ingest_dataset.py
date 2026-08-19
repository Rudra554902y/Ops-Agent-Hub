import os
import json
import uuid
import sys
from datetime import datetime, UTC

# Add workspace directories to sys.path so we can import modules
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from backend.config.settings import settings
from backend.state.ticket_state import TicketState
from backend.persistence import database
from knowledge_service.service import knowledge_service

# Path definitions
DATASETS_DIR = "datasets"
KNOWLEDGE_DIR = os.path.join(DATASETS_DIR, "knowledge")
TICKETS_DIR = os.path.join(DATASETS_DIR, "tickets")
HUMAN_REVIEW_DIR = os.path.join(DATASETS_DIR, "human_review")

print("Initializing Ingestion Pipeline...")

# 1. Initialize SQLite Database
database.init_db()

# 2. Ingest Knowledge Base Documents into ChromaDB
print("\n--- Ingesting Knowledge Base into ChromaDB ---")

ingested_docs = 0
total_chunks_created = 0

# Scan directories recursively
for root, dirs, files in os.walk(KNOWLEDGE_DIR):
    for file in files:
        if file.startswith("."):
            continue
            
        file_path = os.path.join(root, file)
        # Category is the folder name containing the document
        category = os.path.basename(root)
        
        # Read binary file content
        with open(file_path, "rb") as f:
            file_content = f.read()
            
        print(f"Ingesting {file} under category '{category}'...")
        try:
            doc_id = knowledge_service.upload_document(
                file_content=file_content,
                filename=file,
                category=category,
                description=f"Synthetic documentation for {file}",
                uploaded_by="ingest_pipeline"
            )
            ingested_docs += 1
            
            # Fetch doc chunks count from ChromaDB to count total chunks
            doc_data = knowledge_service.get_document(doc_id)
            if doc_data and "chunks" in doc_data:
                total_chunks_created += len(doc_data["chunks"])
        except Exception as e:
            print(f"[ERROR] Failed to ingest {file}: {e}")

# Fetch total vectors stored in collection
collection_count = knowledge_service.collection.count()
print(f"ChromaDB Ingestion Complete: {ingested_docs} documents, {total_chunks_created} chunks, {collection_count} total vectors.")

# 3. Populate SQLite Database with Tickets
print("\n--- Populating SQLite database with Support Tickets ---")

# Load review cases for escalated tickets details
review_map = {}
review_cases_path = os.path.join(HUMAN_REVIEW_DIR, "review_cases.json")
if os.path.exists(review_cases_path):
    with open(review_cases_path, "r", encoding="utf-8") as f:
        rc = json.load(f)
        for case in rc:
            review_map[case["ticket_id"]] = case

# Load tickets list
tickets_path = os.path.join(TICKETS_DIR, "tickets.json")
with open(tickets_path, "r", encoding="utf-8") as f:
    tickets_data = json.load(f)

inserted_tickets = 0
resolved_count = 0
waiting_human_count = 0
processing_count = 0

for t in tickets_data:
    ticket_id = t["ticket_id"]
    title = t["title"]
    description = t["description"]
    expected_cat = t.get("expected_category", "General")
    severity = t.get("expected_severity", "low")
    outcome = t["expected_outcome"]
    
    # Initialize basic ticket state fields
    ticket_state = TicketState(
        ticket_id=ticket_id,
        thread_id=f"thread-{uuid.uuid4().hex[:6].lower()}",
        raw_text=description,
        title=title,
        priority=severity,
        category=expected_cat,
        status="processing", # Default
        user_email=f"user_{uuid.uuid4().hex[:4]}@aethera.com",
        execution_trace=[{
            "node": "START",
            "status": "SUCCESS",
            "time": datetime.now(UTC).isoformat(),
            "duration_ms": 0,
            "message": f"Ingested support ticket {ticket_id}."
        }]
    )
    
    # Check outcome status
    if outcome == "resolved":
        ticket_state.status = "resolved"
        ticket_state.draft_response = f"Grounded resolution for {expected_cat}: Reboot client agent and verify network firewall permissions."
        ticket_state.resolved_at = datetime.now(UTC).isoformat()
        resolved_count += 1
    elif outcome == "waiting_human":
        ticket_state.status = "waiting_human"
        ticket_state.resolved_at = None
        # Populate draft response from review_cases.json if available
        if ticket_id in review_map:
            case = review_map[ticket_id]
            ticket_state.draft_response = case["ai_draft_response"]
            ticket_state.escalation_reason = case["human_correction"] # Set realistic escalation reason
        else:
            ticket_state.draft_response = "AI generated draft response below confidence threshold."
            ticket_state.escalation_reason = "Low validation score."
        waiting_human_count += 1
    else:
        ticket_state.status = "processing"
        processing_count += 1
        
    try:
        # Create ticket in SQLite
        database.create_ticket(ticket_state)
        inserted_tickets += 1
    except Exception as e:
        print(f"[ERROR] Failed to insert ticket {ticket_id}: {e}")

print(f"SQLite Population Complete: {inserted_tickets} tickets inserted.")

# 4. Perform Ingestion Verification Report
print("\n" + "="*50)
print("INGESTION PIPELINE VERIFICATION REPORT")
print("="*50)
print(f"Number of documents ingested:  {ingested_docs}")
print(f"Number of chunks created:      {total_chunks_created}")
print(f"Number of vectors stored:      {collection_count}")
print(f"Number of tickets inserted:    {inserted_tickets}")
print(f"Number of processing tickets:  {processing_count}")
print(f"Number of waiting_human tickets: {waiting_human_count}")
print(f"Number of resolved tickets:    {resolved_count}")
print("="*50)

# 5. Verify Ingestion with a Semantic Search Query
print("\n--- Testing ChromaDB with Semantic Search Query ---")
test_query = "VPN connection timeout 0x800C000B on gateway"
try:
    results = knowledge_service.search_documents(test_query, top_k=5)
    print(f"Search Query: '{test_query}'")
    print(f"Top Similarity Score: {results['retrieval_score']}\n")
    
    for idx, doc in enumerate(results["documents"]):
        print(f"Chunk #{idx+1} [Source: {doc['source']}, Page: {doc['page']}, Score: {doc['score']}]")
        print(f"Content (snippet): {doc['content'][:250]}...\n")
except Exception as e:
    print(f"[ERROR] Semantic search test failed: {e}")
