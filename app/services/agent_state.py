
from typing import TypedDict, Optional, Any


class AgentState(TypedDict, total=False):
    # Facebook customer information
    page_id: str
    sender_id: str
    customer_id: str
    conversation_id: str
    route_reason: str

    # Current message and conversation context
    customer_message: str
    conversation_history: list[dict[str, Any]]

    # AI understanding
    intent: str
    intent_confidence: float
    sentiment: str

    # Customer requirements extracted by AI
    extracted_data: dict[str, Any]

    # Agent routing
    next_action: str
    should_handoff: bool

    # Generated response
    response: str

    # Error tracking
    errors: list[str]
