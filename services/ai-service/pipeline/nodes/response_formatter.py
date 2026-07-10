"""
Response Formatter Node
Sends raw tool_result + original query to Mistral via Ollama for natural language formatting.
"""
import json
import os
from typing import Any

import httpx
import structlog

logger = structlog.get_logger()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral:7b")


async def format_response(state: dict) -> dict:
    """
    Node: Response Formatter
    Takes tool_result (structured data) and formats it into a natural language response
    using the Mistral LLM via Ollama.
    """
    query = state.get("query_text") or state.get("transcribed_text", "")
    tool_result = state.get("tool_result", {})
    role = state.get("role", "employee")
    history = state.get("conversation_history", [])

    # Build conversation context
    context_msgs = []
    for turn in history[-5:]:  # Last 5 turns for context
        context_msgs.append(f"User: {turn.get('query', '')}")
        context_msgs.append(f"Assistant: {turn.get('response', '')}")
    context_str = "\n".join(context_msgs)

    # Build prompt
    data_json = json.dumps(tool_result, default=str, indent=2)

    system_prompt = f"""You are AttendX Copilot, an AI assistant for workforce management.
You are speaking with a user with role: {role.upper()}.
Be concise, friendly, and professional. 
Format numbers clearly. Use bullet points for lists.
If there's no data, say so clearly and suggest what the user can do.
Do not hallucinate data — only use the provided data."""

    user_prompt = f"""
Previous conversation:
{context_str}

User question: {query}

Retrieved data:
{data_json}

Please provide a clear, natural language response based on the data above.
If the data contains records, summarize them helpfully.
"""

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{OLLAMA_BASE_URL}/api/generate",
                json={
                    "model": OLLAMA_MODEL,
                    "prompt": f"<s>[INST] {system_prompt}\n\n{user_prompt} [/INST]",
                    "stream": False,
                    "options": {
                        "temperature": 0.1,
                        "num_ctx": 2048,
                        "num_predict": 512,
                    },
                },
            )
            resp.raise_for_status()
            response_text = resp.json().get("response", "").strip()
    except Exception as e:
        logger.error("LLM formatting failed", error=str(e))
        # Fallback to structured response without LLM
        response_text = _fallback_format(query, tool_result)

    state["response_text"] = response_text
    state["structured_data"] = tool_result  # Raw data for Flutter card rendering
    return state


def _fallback_format(query: str, data: Any) -> str:
    """Simple fallback when LLM is unavailable."""
    if isinstance(data, dict):
        data_type = data.get("type", "unknown")
        if data_type == "attendance":
            records = data.get("records", [])
            if not records:
                return "No attendance records found for the requested period."
            return f"Found {len(records)} attendance records. Most recent: {records[0].get('attendance_status', 'N/A')} on {str(records[0].get('check_in', 'N/A'))[:10]}"
        elif data_type == "leave":
            balances = data.get("balances", [])
            summary = ", ".join([f"{b.get('leave_type_name')}: {b.get('remaining_days')} days remaining" for b in balances[:3]])
            return f"Your leave balances: {summary}"
        elif data_type == "performance":
            goals = data.get("active_goals", [])
            return f"You have {len(goals)} active goal(s)."
    return "I retrieved the requested data. Please see the structured data below."
