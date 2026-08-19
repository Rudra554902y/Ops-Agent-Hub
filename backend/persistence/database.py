import sqlite3
import json
import logging
import requests
from typing import Optional, List
from datetime import datetime, UTC
from backend.config.settings import settings
from backend.state.ticket_state import TicketState

logger = logging.getLogger("Database")

def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.sqlite_db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db() -> None:
    logger.info(f"Initializing SQLite database at: {settings.sqlite_db_path}")
    with get_db_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                ticket_id TEXT PRIMARY KEY,
                thread_id TEXT,
                status TEXT,
                state_json TEXT,
                created_at TEXT,
                updated_at TEXT
            )
        """)
        # Create expression index for access_token lookup performance
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_tickets_access_token 
            ON tickets(json_extract(state_json, '$.access_token'))
        """)
        conn.commit()

def create_ticket(ticket: TicketState) -> None:
    logger.info(f"Saving new ticket {ticket.ticket_id} to database")
    # Pydantic v2 .model_dump_json() serializes datetime objects as ISO-8601 strings
    state_json = ticket.model_dump_json()
    created_str = ticket.created_at.isoformat()
    updated_str = ticket.updated_at.isoformat()

    with get_db_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO tickets (ticket_id, thread_id, status, state_json, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (ticket.ticket_id, ticket.thread_id, ticket.status, state_json, created_str, updated_str)
        )
        conn.commit()

def update_ticket(ticket: TicketState) -> None:
    logger.info(f"Updating ticket {ticket.ticket_id} in database")
    
    if ticket.status == "resolved" and not ticket.resolved_at:
        ticket.resolved_at = datetime.now(UTC).isoformat()
            
    ticket.updated_at = datetime.now(UTC)
    state_json = ticket.model_dump_json()
    updated_str = ticket.updated_at.isoformat()

    with get_db_connection() as conn:
        conn.execute(
            "UPDATE tickets SET thread_id = ?, status = ?, state_json = ?, updated_at = ? WHERE ticket_id = ?",
            (ticket.thread_id, ticket.status, state_json, updated_str, ticket.ticket_id)
        )
        conn.commit()

def get_ticket(ticket_id: str) -> Optional[TicketState]:
    logger.info(f"Retrieving ticket {ticket_id} from database")
    with get_db_connection() as conn:
        row = conn.execute("SELECT state_json FROM tickets WHERE ticket_id = ?", (ticket_id,)).fetchone()
        if row:
            state_data = json.loads(row["state_json"])
            return TicketState(**state_data)
    return None

def get_ticket_by_thread(thread_id: str) -> Optional[TicketState]:
    logger.info(f"Retrieving ticket for thread {thread_id} from database")
    with get_db_connection() as conn:
        row = conn.execute("SELECT state_json FROM tickets WHERE thread_id = ?", (thread_id,)).fetchone()
        if row:
            state_data = json.loads(row["state_json"])
            return TicketState(**state_data)
    return None

def get_ticket_by_token(access_token: str) -> Optional[TicketState]:
    logger.info("Retrieving ticket by access token")
    with get_db_connection() as conn:
        row = conn.execute(
            "SELECT state_json FROM tickets WHERE json_extract(state_json, '$.access_token') = ?",
            (access_token,)
        ).fetchone()
        if row:
            state_data = json.loads(row["state_json"])
            return TicketState(**state_data)
    return None

def list_tickets() -> List[TicketState]:
    logger.info("Listing all tickets from database")
    tickets = []
    with get_db_connection() as conn:
        rows = conn.execute("SELECT state_json FROM tickets ORDER BY created_at DESC").fetchall()
        for row in rows:
            state_data = json.loads(row["state_json"])
            tickets.append(TicketState(**state_data))
    return tickets
