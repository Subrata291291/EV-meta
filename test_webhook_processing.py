
import asyncio
from unittest.mock import patch, AsyncMock

from app.main import process_customer_message


def test_webhook_processing():

    sample_event = {
        "page_id": "1321208531075672",
        "sender_id": "CUSTOMER_PSID_123",
        "recipient_id": "1321208531075672",
        "message_text": "What is the price of electric scooter?",
        "message_id": "TEST_MESSAGE_001",
        "timestamp": 1797500000000
    }

    expected_response = (
        "Our showroom team will share the pricing details with you directly."
    )

    mock_agent_result = {
        "intent": "pricing_inquiry",
        "response": expected_response,
        "extracted_data": None,
        "next_action": "pricing_response"
    }

    with (
        patch(
            "app.main.get_or_create_customer",
            return_value={"id": "customer-1"}
        ),
        patch(
            "app.main.get_or_create_conversation",
            return_value={"id": "conversation-1"}
        ),
        patch(
            "app.main.get_recent_conversation_history",
            return_value=[]
        ),
        patch(
            "app.main.save_message",
            side_effect=[
                {"duplicate": False, "message": {"id": "db-message-1"}},
                {"duplicate": False, "message": {"id": "db-message-2"}}
            ]
        ),
        patch(
            "app.main.claim_message_for_processing",
            return_value={"processing_attempts": 1}
        ),
        patch("app.main.update_message_status"),
        patch(
            "app.main.agent_graph.ainvoke",
            new_callable=AsyncMock,
            return_value=mock_agent_result
        ),
        patch(
            "app.main.enforce_response_policy",
            return_value=expected_response
        ),
        patch(
            "app.main.send_messenger_message",
            new_callable=AsyncMock,
            return_value={
                "recipient_id": "CUSTOMER_PSID_123",
                "message_id": "MOCK_REPLY_001"
            }
        ) as mock_send
    ):

        asyncio.run(process_customer_message(sample_event))

        mock_send.assert_awaited_once_with(
            page_id="1321208531075672",
            recipient_psid="CUSTOMER_PSID_123",
            message_text=expected_response
        )

    print("\nWEBHOOK PROCESSING TEST PASSED!")
