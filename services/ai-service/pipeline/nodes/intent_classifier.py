"""
Intent Classifier Node
Classifies the user's query into one of 6 intents.
Uses a keyword-pattern approach + LLM fallback for ambiguous cases.
"""
import re
from typing import Dict, Any

import structlog

logger = structlog.get_logger()

INTENT_PATTERNS: Dict[str, list] = {
    "attendance_query": [
        r"attendance", r"check.?in", r"check.?out", r"working hours?",
        r"present", r"absent", r"late", r"shift", r"punch",
    ],
    "leave_query": [
        r"leave", r"vacation", r"off day", r"holiday", r"sick",
        r"time off", r"leave balance", r"approve leave",
    ],
    "performance_query": [
        r"performance", r"kpi", r"okr", r"goal", r"review",
        r"score", r"rating", r"achievement", r"target",
    ],
    "recognition_query": [
        r"recognition", r"badge", r"award", r"points?", r"leaderboard",
        r"reward", r"appreciate", r"kudos",
    ],
    "ai_recommendation_query": [
        r"attrition", r"promotion", r"skill gap", r"recommend",
        r"predict", r"risk", r"ranking", r"readiness",
    ],
    "general_query": [],  # fallback
}


async def classify_intent(state: dict) -> dict:
    """
    Node: Intent Classifier

    Classifies query_text into one of:
    attendance_query | leave_query | performance_query |
    recognition_query | ai_recommendation_query | general_query
    """
    query = (state.get("query_text") or state.get("transcribed_text") or "").lower()

    best_intent = "general_query"
    best_score = 0

    for intent, patterns in INTENT_PATTERNS.items():
        if not patterns:
            continue
        score = sum(1 for p in patterns if re.search(p, query))
        if score > best_score:
            best_score = score
            best_intent = intent

    # Confidence: normalized pattern match score
    total_patterns = sum(len(p) for p in INTENT_PATTERNS.values() if p)
    confidence = min(1.0, best_score / max(1, len(INTENT_PATTERNS[best_intent])))

    logger.info(
        "Intent classified",
        query_preview=query[:50],
        intent=best_intent,
        confidence=confidence,
    )

    state["intent"] = best_intent
    state["confidence"] = confidence
    return state
