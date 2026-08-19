import logging
try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    try:
        from mcp.server.mcpserver import MCPServer as FastMCP
    except ImportError:
        class FastMCP:
            def __init__(self, name: str):
                self.name = name
            def tool(self, name: str):
                def decorator(func):
                    return func
                return decorator
from ..tools.tools import (
    search_knowledge_tool,
    notify_human_tool,
    send_resolution_tool,
    log_execution_tool
)

logger = logging.getLogger("MCPServer")

# Create local in-process MCP server instance
mcp_server = FastMCP("OpsAgentHub")

# Register MCP tools conforming to Section 8 contracts of Blueprint
@mcp_server.tool(name="search_knowledge")
def search_knowledge(query: str) -> list:
    """
    Search the existing knowledge base using the user's query.
    """
    logger.info("MCP search_knowledge tool wrapper triggered")
    return search_knowledge_tool(query)

@mcp_server.tool(name="notify_human")
def notify_human(ticket_id: str, title: str, confidence: float, reason: str) -> bool:
    """
    Escalate a low confidence ticket to human review.
    """
    logger.info("MCP notify_human tool wrapper triggered")
    return notify_human_tool(ticket_id, title, confidence, reason)

@mcp_server.tool(name="send_resolution")
def send_resolution(ticket_id: str, response_text: str) -> bool:
    """
    Send resolution response back to the user.
    """
    logger.info("MCP send_resolution tool wrapper triggered")
    return send_resolution_tool(ticket_id, response_text)

@mcp_server.tool(name="log_execution")
def log_execution(ticket_id: str, node_name: str, event_message: str) -> bool:
    """
    Audit log ticket workflow execution event.
    """
    logger.info("MCP log_execution tool wrapper triggered")
    return log_execution_tool(ticket_id, node_name, event_message)
