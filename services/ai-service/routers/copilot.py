"""
Copilot Router
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from pydantic import BaseModel

from shared.auth.middleware import require_auth, TokenData
from pipeline.graph import get_graph, initialize_memory

router = APIRouter()

class CopilotQuery(BaseModel):
    query: str
    session_id: str

@router.post("/chat", status_code=status.HTTP_200_OK)
async def chat(
    request: CopilotQuery,
    token: TokenData = Depends(require_auth),
):
    try:
        # Initialize LangGraph graph
        graph = get_graph()
        
        # Invoke graph
        # Note: the actual memory management using Redis occurs within the nodes
        result = graph.invoke({
            "query": request.query,
            "session_id": request.session_id,
            "user_id": token.user_id,
            "tenant_id": token.tenant_id,
            "role": token.roles[0] if token.roles else "EMPLOYEE",
        })
        
        return {"success": True, "data": {"response": result.get("formatted_response", "Sorry, I couldn't process that.")}, "errors": []}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/voice", status_code=status.HTTP_200_OK)
async def voice_chat(
    audio_file: UploadFile = File(...),
    session_id: str = Form(...),
    token: TokenData = Depends(require_auth),
):
    try:
        # Mock transcription logic
        transcribed_text = "What is my current leave balance?"
        
        graph = get_graph()
        result = graph.invoke({
            "query": transcribed_text,
            "session_id": session_id,
            "user_id": token.user_id,
            "tenant_id": token.tenant_id,
            "role": token.roles[0] if token.roles else "EMPLOYEE",
        })
        
        return {
            "success": True, 
            "data": {
                "response": result.get("formatted_response", "Sorry."),
                "transcribed_text": transcribed_text
            }, 
            "errors": []
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
