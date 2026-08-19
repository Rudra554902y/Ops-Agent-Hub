import sys
import os

# Ensure project root is in sys.path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from backend.api import tickets, knowledge, review, execution, tracking
from backend.persistence import database
import logging

# Setup basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("App")

# Initialize database table schemas on startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing database schemas...")
    database.init_db()
    logger.info("Startup sequence complete.")
    
    yield
    
    logger.info("Shutting down application...")
    

app = FastAPI(
    title="Ops Agent Hub API",
    description="Backend API for Ops Agent Hub",
    version="1.0",
    lifespan=lifespan
)

# Include routers according to blueprint routes
app.include_router(tickets.router, prefix="/tickets", tags=["Tickets"])
app.include_router(review.router, prefix="/tickets", tags=["Review"])
app.include_router(knowledge.router, prefix="/knowledge", tags=["Knowledge Service"])
app.include_router(execution.router, prefix="/executions", tags=["Execution History"])
app.include_router(tracking.router, tags=["Tracking"])

@app.get("/")
def read_root():
    return {"message": "Ops Agent Hub backend active."}
