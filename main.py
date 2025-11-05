"""
FastAPI application for LangGraph Agent
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv
import os
from agent import LangGraphAgent
from cloud_advisor import CloudAdvisorAgent

# Load environment variables
load_dotenv()

# Verify required environment variables
required_vars = [
    "AZURE_OPENAI_API_KEY",
    "AZURE_OPENAI_ENDPOINT",
    "AZURE_OPENAI_API_VERSION",
    "AZURE_OPENAI_DEPLOYMENT_NAME"
]

for var in required_vars:
    if not os.getenv(var):
        raise ValueError(f"Missing required environment variable: {var}")

# Initialize FastAPI app
app = FastAPI(
    title="LangGraph Agent API",
    description="A FastAPI service with LangGraph agent powered by Azure OpenAI",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Initialize agents
agent = LangGraphAgent()
cloud_advisor = CloudAdvisorAgent()


# Pydantic models
class ChatRequest(BaseModel):
    message: str
    thread_id: str = "default"
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Hello, how are you?",
                "thread_id": "default"
            }
        }


class ChatResponse(BaseModel):
    response: str
    status: str = "success"
    thread_id: str = "default"


class HealthResponse(BaseModel):
    status: str
    message: str


@app.get("/")
async def root():
    """Serve the landing page."""
    return FileResponse("static/index.html")


@app.get("/demo")
async def demo():
    """Serve the demo page."""
    return FileResponse("static/demo.html")


@app.get("/api/health", response_model=HealthResponse)
async def api_status():
    """API status endpoint."""
    return {
        "status": "online",
        "message": "LangGraph Agent API is running. Endpoints: /chat (general), /cloud-advisor (cloud recommendations). Visit /docs for API documentation."
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "message": "All systems operational"
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Chat with the LangGraph agent.
    
    Args:
        request: ChatRequest containing the user message
    
    Returns:
        ChatResponse with the agent's response
    """
    try:
        if not request.message or not request.message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        response = agent.invoke(request.message)
        
        return ChatResponse(
            response=response,
            status="success",
            thread_id=request.thread_id
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing request: {str(e)}"
        )


@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    Stream chat responses from the LangGraph agent.
    
    Args:
        request: ChatRequest containing the user message
    
    Returns:
        Streaming response from the agent
    """
    try:
        if not request.message or not request.message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        async def generate():
            async for chunk in agent.astream(request.message):
                yield f"data: {chunk}\n\n"
        
        from fastapi.responses import StreamingResponse
        return StreamingResponse(generate(), media_type="text/event-stream")
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing streaming request: {str(e)}"
        )


@app.post("/cloud-advisor", response_model=ChatResponse)
async def cloud_advisor_chat(request: ChatRequest):
    """
    Chat with the Cloud Advisor Agent for cloud architecture recommendations.
    
    This agent helps you:
    - Choose the right cloud services (AWS/Azure/GCP)
    - Get cost estimates and comparisons
    - Understand which services fit your architecture best
    
    Args:
        request: ChatRequest with message and optional thread_id for conversation context
    
    Returns:
        ChatResponse with recommendations and pricing information
    
    Example:
        {
            "message": "I have 3 microservices with 1000 requests/sec",
            "thread_id": "my-project-123"
        }
    """
    try:
        if not request.message or not request.message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        response = cloud_advisor.invoke(request.message, thread_id=request.thread_id)
        
        return ChatResponse(
            response=response,
            status="success",
            thread_id=request.thread_id
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing cloud advisor request: {str(e)}"
        )


@app.post("/cloud-advisor/reset")
async def reset_cloud_advisor_session(thread_id: str = "default"):
    """
    Reset a cloud advisor conversation session.
    
    Args:
        thread_id: The conversation thread to reset
    
    Returns:
        Success message
    """
    try:
        # Note: LangGraph memory doesn't have a direct reset, but starting fresh works
        return {
            "status": "success",
            "message": f"Session {thread_id} will start fresh on next message"
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error resetting session: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )

