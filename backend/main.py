"""
FastAPI server for AI chatbot backend.
Provides /api/chat endpoint for frontend integration.

Run with: uvicorn backend.main:app --reload --host 0.0.0.0 --port 3000
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager
from backend.database import init_database, save_message
from backend.vector_store import initialize_vector_store
from backend.llm import generate_response


# Lifespan context manager for startup/shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events."""
    # Startup
    print("=" * 60)
    print("Starting AI Chatbot Backend Server")
    print("=" * 60)

    # Initialize database
    print("\nInitializing database...")
    init_database()

    # Initialize vector store
    print("\nInitializing vector store...")
    initialize_vector_store()

    print("\n" + "=" * 60)
    print("Server ready! Listening on http://0.0.0.0:3000")
    print("API endpoint: POST /api/chat")
    print("=" * 60 + "\n")

    yield

    # Shutdown
    print("\nShutting down server...")


# Create FastAPI app
app = FastAPI(
    title="AI Chatbot Backend",
    description="Backend API for AI-powered chatbot with RAG",
    version="1.0.0",
    lifespan=lifespan
)


# CORS middleware - Allow all origins in development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response models
class ChatRequest(BaseModel):
    """Request body for /api/chat endpoint."""
    message: Optional[str] = None
    sessionId: str
    action: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    """Response body for /api/chat endpoint."""
    message: Optional[str] = None
    components: Optional[List[Dict[str, Any]]] = None


class ErrorResponse(BaseModel):
    """Error response body."""
    error: str


# Health check endpoint
@app.get("/")
async def root():
    """Root endpoint - health check."""
    return {
        "status": "ok",
        "service": "AI Chatbot Backend",
        "version": "1.0.0"
    }


# Main chat endpoint
@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main chat endpoint for frontend.
    Handles both text messages and UI component actions.

    Args:
        request: ChatRequest with message/action and sessionId

    Returns:
        ChatResponse with AI message and/or UI components

    Raises:
        HTTPException: For validation errors or internal errors
    """
    try:
        # 1. Validate request
        if not request.sessionId:
            raise HTTPException(status_code=400, detail="sessionId is required")

        if not request.message and not request.action:
            raise HTTPException(
                status_code=400,
                detail="Either 'message' or 'action' must be provided"
            )

        print(f"\n[{request.sessionId[:8]}] Request: message={request.message}, action={request.action}")

        # 2. Save user input to database
        if request.message:
            save_message(
                session_id=request.sessionId,
                role="user",
                content=request.message
            )

        if request.action:
            save_message(
                session_id=request.sessionId,
                role="user",
                action=request.action,
                action_data=request.data
            )

        # 3. Generate AI response
        ai_response = generate_response(
            user_message=request.message,
            session_id=request.sessionId,
            action=request.action,
            action_data=request.data
        )

        # 4. Save AI response to database
        if ai_response.get('message'):
            save_message(
                session_id=request.sessionId,
                role="assistant",
                content=ai_response['message']
            )

        if ai_response.get('components'):
            save_message(
                session_id=request.sessionId,
                role="component",
                components=ai_response['components']
            )

        # 5. Return response
        print(f"[{request.sessionId[:8]}] Response: message={bool(ai_response.get('message'))}, components={len(ai_response.get('components', []))}")

        return ChatResponse(
            message=ai_response.get('message'),
            components=ai_response.get('components')
        )

    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        # Log and return 500 for unexpected errors
        print(f"Error processing request: {e}")
        raise HTTPException(
            status_code=500,
            detail="An internal error occurred. Please try again."
        )


# Error handler for 404
@app.get("/{path:path}")
async def catch_all(path: str):
    """Catch-all route for undefined endpoints."""
    return {
        "error": "Not found",
        "message": f"Endpoint '/{path}' does not exist. Use POST /api/chat for chat functionality."
    }


if __name__ == "__main__":
    # This allows running the server directly with: python backend/main.py
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=3000,
        reload=True
    )
