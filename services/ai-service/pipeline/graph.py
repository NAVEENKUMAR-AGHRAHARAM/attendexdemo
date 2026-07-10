"""
LangGraph Copilot Pipeline
5-node DAG: intent_classifier → query_router → tool_executor → response_formatter → memory_manager
"""
import json
import os
import time
from typing import TypedDict, Optional, List, Literal, Any

from langgraph.graph import StateGraph, END
from langchain_ollama import OllamaLLM
import structlog

from pipeline.nodes.intent_classifier import classify_intent
from pipeline.nodes.query_router import route_query
from pipeline.nodes.tool_executor import execute_tool
from pipeline.nodes.response_formatter import format_response
from pipeline.nodes.memory_manager import save_to_memory, load_memory

logger = structlog.get_logger()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral:7b")

# Initialize LLM once
llm = OllamaLLM(
    base_url=OLLAMA_BASE_URL,
    model=OLLAMA_MODEL,
    temperature=0.1,
    num_ctx=4096,
)


class CopilotState(TypedDict):
    """State passed through the LangGraph pipeline."""
    employee_id: str
    session_id: str
    role: str  # employee | manager | hr
    query_text: str
    transcribed_text: Optional[str]

    # Populated by nodes
    intent: Optional[str]
    confidence: Optional[float]
    tool_result: Optional[Any]
    response_text: Optional[str]
    structured_data: Optional[Any]
    conversation_history: List[dict]
    processing_start_ms: int
    error: Optional[str]


def build_copilot_graph():
    """Build and compile the LangGraph copilot pipeline."""
    graph = StateGraph(CopilotState)

    # Add nodes
    graph.add_node("intent_classifier", classify_intent)
    graph.add_node("query_router", route_query)
    graph.add_node("tool_executor", execute_tool)
    graph.add_node("response_formatter", format_response)
    graph.add_node("memory_manager", save_to_memory)

    # Define edges
    graph.set_entry_point("intent_classifier")
    graph.add_edge("intent_classifier", "query_router")
    graph.add_edge("query_router", "tool_executor")
    graph.add_edge("tool_executor", "response_formatter")
    graph.add_edge("response_formatter", "memory_manager")
    graph.add_edge("memory_manager", END)

    return graph.compile()


# Singleton compiled graph
_compiled_graph = None


def get_copilot_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_copilot_graph()
    return _compiled_graph


async def run_copilot_pipeline(
    employee_id: str,
    session_id: str,
    role: str,
    query_text: str,
    transcribed_text: Optional[str] = None,
) -> dict:
    """
    Run the complete copilot pipeline and return the result.
    """
    start_ms = int(time.time() * 1000)

    # Load conversation history from Redis
    history = await load_memory(employee_id, session_id)

    initial_state: CopilotState = {
        "employee_id": employee_id,
        "session_id": session_id,
        "role": role,
        "query_text": query_text,
        "transcribed_text": transcribed_text,
        "intent": None,
        "confidence": None,
        "tool_result": None,
        "response_text": None,
        "structured_data": None,
        "conversation_history": history,
        "processing_start_ms": start_ms,
        "error": None,
    }

    graph = get_copilot_graph()
    final_state = await graph.ainvoke(initial_state)

    processing_time_ms = int(time.time() * 1000) - start_ms

    return {
        "response_text": final_state.get("response_text", "I could not process your request."),
        "structured_data": final_state.get("structured_data"),
        "session_id": session_id,
        "intent_classified": final_state.get("intent"),
        "confidence_score": final_state.get("confidence", 0.0),
        "processing_time_ms": processing_time_ms,
    }
