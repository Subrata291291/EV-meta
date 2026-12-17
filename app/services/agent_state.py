
from typing import TypedDict, Any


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
    detection_method: str  # deterministic, llm, fallback

    # Customer requirements extracted by AI or rules
    extracted_data: dict[str, Any]

    # Agent routing
    next_action: str
    should_handoff: bool

    # Deterministic response, when LLM is not required
    deterministic_response: str

    # Generated response
    response: str

    # Error tracking
    errors: list[str]
