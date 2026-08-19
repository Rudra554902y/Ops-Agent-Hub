# 🤖 Ops Agent Hub

> **Intelligent Multi-Agent Orchestration for IT Operations, Knowledge Retrieval & Support Automation**

Ops Agent Hub is an enterprise-grade AI operations platform built with **FastAPI**, **LangGraph**, **ChromaDB**, and **Streamlit**. It automates support ticket ingestion, intelligent triage, semantic knowledge retrieval via Model Context Protocol (MCP), grounded response synthesis, quality validation, and human-in-the-loop escalation workflows.

---

## 🌟 Key Features

- **Multi-Agent Orchestration (LangGraph)**:
  - **Triage Agent**: Categorizes incoming tickets (VPN, Authentication, Database, Network, etc.), assigns severity, and calculates initial confidence.
  - **Knowledge Agent & MCP Tooling**: Formulates targeted search queries and executes semantic vector retrieval against internal knowledge bases via local MCP tools.
  - **Action Agent**: Synthesizes structured, grounded resolution responses using retrieved context documents.
  - **Validation Agent**: Evaluates resolution confidence and retrieval scores against configurable quality thresholds, routing to either automatic resolution or human review.
- **Knowledge Base Ingestion Service**:
  - Multi-format document parser supporting PDF (PyMuPDF), Word (`.docx`), Excel/CSV (`.xlsx`, `.csv`), PowerPoint (`.pptx`), and Markdown/Text.
  - Embeddings powered by `all-MiniLM-L6-v2` with persistent ChromaDB storage.
- **Human-in-the-Loop Operator Console**:
  - Review queue for escalated tickets with full context inspection (raw ticket, reason, AI confidence, retrieved snippets).
  - Editable draft resolution response with one-click approval & customer dispatch.
  - Live knowledge base upload directly from the review console for continuous learning.
- **Customer Self-Service & Ticket Tracking**:
  - Secure token-based ticket tracking and lifecycle transparency.
  - Email notifications via Resend API and team alerts via Slack Webhooks.
- **Auditing & Execution Trace Viewer**:
  - Node-by-node execution tracing with precise latency metrics and step logs.

---

## 🏗️ Architecture Overview

```
                          ┌──────────────────────────┐
                          │   Support Ticket Input   │
                          │   (API / Customer UI)    │
                          └─────────────┬────────────┘
                                        │
                                        ▼
                          ┌──────────────────────────┐
                          │       Triage Agent       │
                          │   Category & Severity    │
                          └─────────────┬────────────┘
                                        │
                                        ▼
                          ┌──────────────────────────┐
                          │     Knowledge Agent      │
                          │  (MCP -> ChromaDB Store) │
                          └─────────────┬────────────┘
                                        │
                                        ▼
                          ┌──────────────────────────┐
                          │       Action Agent       │
                          │ Grounded Resolution Plan │
                          └─────────────┬────────────┘
                                        │
                                        ▼
                          ┌──────────────────────────┐
                          │     Validation Agent     │
                          └──────┬────────────┬──────┘
                                 │            │
            Confidence >= Threshold          Confidence < Threshold
                                 │            │
                                 ▼            ▼
                    ┌─────────────────┐  ┌───────────────────────┐
                    │ Resolved & Sent │  │ Human Operator Review │
                    │ (Email/Tracking)│  │ (Slack Alert + UI)    │
                    └─────────────────┘  └───────────────────────┘
```

---

## 📁 Repository Structure

```
.
├── agents/                     # Agent prompts & system templates
│   └── prompts/
├── backend/                    # FastAPI backend & core services
│   ├── api/                    # REST API routes (tickets, knowledge, review, tracking, execution)
│   ├── config/                 # Pydantic settings & application constants
│   ├── graph/                  # LangGraph workflow, nodes, and routing logic
│   ├── notifications/          # Email (Resend) and Slack webhook integrations
│   ├── persistence/            # SQLite database schema & repository layer
│   └── state/                  # TicketState schema & execution models
├── datasets/                   # Sample knowledge base docs and tickets
│   └── knowledge/
├── frontend/                   # Streamlit UI
│   ├── pages/                  # Multipage UI (Submission, Tracking, Human Review, Trace)
│   ├── api.py                  # API client wrapper
│   └── app.py                  # Main dashboard console
├── knowledge_service/          # Document parsers, chunking, and ChromaDB vector store
├── mcp/                        # Model Context Protocol tools & server handlers
├── .env.example                # Environment configuration template
├── ingest_dataset.py           # Script to ingest sample datasets into ChromaDB
├── requirements.txt            # Python dependencies
└── README.md
```

---

## 🚀 Getting Started

### 1. Prerequisites

- Python 3.10+ (tested on Python 3.11, 3.12, 3.14)
- Git

### 2. Installation

Clone the repository and create a virtual environment:

```bash
git clone https://github.com/your-username/ops-agent-hub.git
cd ops-agent-hub

python -m venv .venv

# On Windows:
.venv\Scripts\activate

# On macOS/Linux:
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Environment Configuration

Copy the example configuration file:

```bash
cp .env.example .env
```

Edit `.env` and fill in your API credentials:

```ini
# LLM Provider Configuration (Groq / Grok)
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-120b
GROQ_BASE_URL=https://api.groq.com/openai/v1

# Database & Vector Storage
SQLITE_DB_PATH=ops_agent_hub.db
CHROMA_PERSIST_DIR=chroma_db

# Slack Alert Webhooks (Optional)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
SLACK_ENABLED=false

# Resend Email Integration (Optional)
RESEND_API_KEY=your_resend_api_key_here
RESEND_FROM_EMAIL=onboarding@resend.dev
FRONTEND_BASE_URL=http://localhost:8501
```

### 4. Ingest Knowledge Base Documents

Populate the ChromaDB vector database with the built-in knowledge base datasets:

```bash
python ingest_dataset.py
```

---

## 🖥️ Running the Application

### Start the Backend API (FastAPI)

```bash
python -m uvicorn backend.api.app:app --host 0.0.0.0 --port 8000 --reload
```

- **Backend API**: `http://localhost:8000`
- **Interactive Swagger Docs**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

### Start the Frontend Console (Streamlit)

In a separate terminal window:

```bash
streamlit run frontend/app.py --server.port 8501
```

- **Streamlit Console**: `http://localhost:8501`

---

## 📡 API Endpoints Summary

| Method | Path | Description |
| :--- | :--- | :--- |
| `POST` | `/tickets` | Create a new support ticket and trigger the AI workflow |
| `GET` | `/tickets/{ticket_id}` | Retrieve ticket details and current execution status |
| `GET` | `/tickets/escalated` | List all tickets awaiting operator review |
| `GET` | `/tickets/{ticket_id}/review` | Fetch complete review bundle for an escalated ticket |
| `POST` | `/tickets/{ticket_id}/resume` | Approve or re-run workflow with human feedback |
| `GET` | `/api/tickets/track` | Customer tracking endpoint using secure access token |
| `GET` | `/executions/{thread_id}` | Retrieve node-level execution trace history |
| `POST` | `/knowledge/upload` | Ingest new document into ChromaDB knowledge store |
| `POST` | `/knowledge/search` | Semantic query against knowledge base |

---

## 🧪 Testing

Run test suites using `pytest`:

```bash
pytest
```

---

## 🛡️ License

This project is licensed under the MIT License.
