
from typing import get_type_hints

from app.services.agent_state import AgentState


def test_agent_state_is_typed_dict():
    assert AgentState.__total__ is False


def test_agent_state_fields_are_optional():
    assert AgentState.__required_keys__ == set()

    assert "page_id" in AgentState.__optional_keys__
    assert "customer_message" in AgentState.__optional_keys__
    assert "intent" in AgentState.__optional_keys__
    assert "response" in AgentState.__optional_keys__


def test_agent_state_field_annotations():
    annotations = get_type_hints(AgentState)

    assert annotations["page_id"] is str
    assert annotations["sender_id"] is str
    assert annotations["customer_message"] is str
    assert annotations["intent"] is str
    assert annotations["intent_confidence"] is float
    assert annotations["should_handoff"] is bool
    assert annotations["response"] is str
    assert annotations["errors"] == list[str]


def test_agent_state_stores_customer_information():
    test_state: AgentState = {
        "page_id": "1381796928342964",
        "sender_id": "TEST_CUSTOMER_001",
        "customer_message": (
            "I need an electric scooter for daily commuting."
        ),
        "intent": "product_inquiry",
        "intent_confidence": 0.95,
        "sentiment": "positive",
        "next_action": "lead_qualification",
        "should_handoff": False,
        "response": "",
        "errors": []
    }

    assert test_state["page_id"] == "1381796928342964"
    assert test_state["sender_id"] == "TEST_CUSTOMER_001"
    assert test_state["intent"] == "product_inquiry"
    assert test_state["intent_confidence"] == 0.95
    assert test_state["should_handoff"] is False


def test_agent_state_can_be_created_with_partial_data():
    test_state: AgentState = {
        "customer_message": "Hello"
    }

    assert test_state["customer_message"] == "Hello"
    assert "page_id" not in test_state
