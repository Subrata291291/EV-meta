
from app.services.agent_state import AgentState

test_state: AgentState = {
    "page_id": "1381796928342964",
    "sender_id": "TEST_CUSTOMER_001",
    "customer_message": "I need an electric scooter for daily commuting.",
    "conversation_history": [],
    "intent": "product_inquiry",
    "intent_confidence": 0.95,
    "sentiment": "positive",
    "extracted_data": {
        "intended_usage": "daily commuting",
        "daily_distance_km": None,
        "budget_min": None,
        "budget_max": None
    },
    "next_action": "lead_qualification",
    "should_handoff": False,
    "response": "",
    "errors": []
}

print("AgentState created successfully!")
print("Customer message:", test_state["customer_message"])
print("Detected intent:", test_state["intent"])
print("Next action:", test_state["next_action"])
