"""Query Router Node — routes to the correct tool based on intent."""


async def route_query(state: dict) -> dict:
    """Routes intent to tool name. Pure mapping, no side effects."""
    INTENT_TO_TOOL = {
        "attendance_query": "attendance_tool",
        "leave_query": "leave_tool",
        "performance_query": "performance_tool",
        "recognition_query": "recognition_tool",
        "ai_recommendation_query": "recommendation_tool",
        "general_query": "general_tool",
    }
    state["tool_name"] = INTENT_TO_TOOL.get(state.get("intent", "general_query"), "general_tool")
    return state
