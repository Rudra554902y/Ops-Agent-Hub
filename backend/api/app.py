from fastapi import FastAPI
from backend.api import tickets, knowledge, review, execution
from backend.persistence.database import init_db
import logging

# Setup basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("App")

app = FastAPI(
    title="Ops Agent Hub API",
    description="Backend API for Ops Agent Hub",
    version="1.0"
)

# Initialize database table schemas on startup
@app.on_event("startup")
def startup_event():
    logger.info("Initializing database schemas...")
    init_db()
    logger.info("Startup sequence complete.")

# Include routers according to blueprint routes
app.include_router(tickets.router, prefix="/tickets", tags=["Tickets"])
app.include_router(review.router, prefix="/tickets", tags=["Review"])
app.include_router(knowledge.router, prefix="/knowledge", tags=["Knowledge Service"])
app.include_router(execution.router, prefix="/executions", tags=["Execution History"])

@app.get("/")
def read_root():
    return {"message": "Ops Agent Hub backend active."}
