"""
LangGraph tool definitions for orchestration workflow.
Each tool wraps existing database/vector store functions with error handling.
"""

import asyncio
import logging
from typing import Dict, Any
from langchain_core.tools import tool

# Import existing functions
from vector_store import hybrid_search
from database import get_conversation_history, get_lead, get_preferences

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@tool
async def rag_search_tool(query: str, top_k: int = 3) -> Dict[str, Any]:
    """
    Query business knowledge base using hybrid search (vector + keyword).

    Use this tool when the user asks about business-specific information like:
    - Products, services, or offerings
    - Pricing or packages
    - Business policies or procedures
    - Location or contact information
    - Any domain-specific knowledge

    Args:
        query: Search query derived from user message
        top_k: Number of results to return (default 3, max 10)

    Returns:
        Dictionary with success flag, results list, and optional error message
    """
    try:
        # Validate inputs
        if not query or not isinstance(query, str) or len(query.strip()) == 0:
            return {
                "success": False,
                "results": [],
                "error": "Query must be a non-empty string"
            }

        # Validate top_k
        if not isinstance(top_k, int) or top_k < 1:
            top_k = 3
        if top_k > 10:
            top_k = 10

        # Execute hybrid search in thread pool (it's synchronous)
        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(None, hybrid_search, query, top_k)

        return {
            "success": True,
            "results": results,
            "count": len(results)
        }

    except Exception as e:
        logger.warning(f"RAG search tool failed: {e}")
        return {
            "success": False,
            "results": [],
            "error": f"Vector store unavailable: {str(e)}"
        }


@tool
async def conversation_history_tool(session_id: str, limit: int = 10) -> Dict[str, Any]:
    """
    Retrieve recent conversation messages for context.

    Use this tool when:
    - User refers to previous parts of conversation ("as I mentioned", "you said")
    - User asks follow-up questions that need context
    - Need to understand conversation flow

    Args:
        session_id: User session identifier
        limit: Maximum number of messages to retrieve (default 10, max 50)

    Returns:
        Dictionary with success flag, history list, and optional error message
    """
    try:
        # Validate inputs
        if not session_id or not isinstance(session_id, str) or len(session_id.strip()) == 0:
            return {
                "success": False,
                "history": [],
                "error": "session_id must be a non-empty string"
            }

        # Validate limit
        if not isinstance(limit, int) or limit < 1:
            limit = 10
        if limit > 50:
            limit = 50

        # Execute in thread pool (synchronous function)
        loop = asyncio.get_event_loop()
        history = await loop.run_in_executor(None, get_conversation_history, session_id, limit)

        return {
            "success": True,
            "history": history,
            "message_count": len(history)
        }

    except Exception as e:
        logger.warning(f"Conversation history tool failed: {e}")
        return {
            "success": False,
            "history": [],
            "error": f"Database unavailable: {str(e)}"
        }


@tool
async def lead_status_tool(session_id: str) -> Dict[str, Any]:
    """
    Check if lead information has been collected for this session.

    Use this tool when:
    - User shows interest and you might need to collect contact information
    - Deciding whether to show a lead collection form
    - Need to know what lead information is already available

    Args:
        session_id: User session identifier

    Returns:
        Dictionary with success flag, lead_collected boolean, lead_data, and optional error
    """
    try:
        # Validate input
        if not session_id or not isinstance(session_id, str) or len(session_id.strip()) == 0:
            return {
                "success": False,
                "lead_collected": False,
                "lead_data": None,
                "error": "session_id must be a non-empty string"
            }

        # Execute in thread pool (synchronous function)
        loop = asyncio.get_event_loop()
        lead_data = await loop.run_in_executor(None, get_lead, session_id)

        return {
            "success": True,
            "lead_collected": lead_data is not None,
            "lead_data": lead_data
        }

    except Exception as e:
        logger.warning(f"Lead status tool failed: {e}")
        return {
            "success": False,
            "lead_collected": False,
            "lead_data": None,
            "error": f"Database unavailable: {str(e)}"
        }


@tool
async def preferences_tool(session_id: str) -> Dict[str, Any]:
    """
    Get user preferences collected so far for this session.

    Use this tool when:
    - User mentions preferences or requirements
    - Need to personalize response based on user's stated preferences
    - Deciding whether to collect additional preference information

    Args:
        session_id: User session identifier

    Returns:
        Dictionary with success flag, preferences dict, and optional error message
    """
    try:
        # Validate input
        if not session_id or not isinstance(session_id, str) or len(session_id.strip()) == 0:
            return {
                "success": False,
                "preferences": {},
                "error": "session_id must be a non-empty string"
            }

        # Execute in thread pool (synchronous function)
        loop = asyncio.get_event_loop()
        preferences = await loop.run_in_executor(None, get_preferences, session_id)

        return {
            "success": True,
            "preferences": preferences,
            "preference_count": len(preferences)
        }

    except Exception as e:
        logger.warning(f"Preferences tool failed: {e}")
        return {
            "success": False,
            "preferences": {},
            "error": f"Database unavailable: {str(e)}"
        }


# Export tools as a list for easy binding
ALL_TOOLS = [
    rag_search_tool,
    conversation_history_tool,
    lead_status_tool,
    preferences_tool
]
