
import json
import hmac
import hashlib

from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient

from app.main import app


def test_webhook_e2e():

    app_secret = "test_secret_for_e2e"

    payload = {
        "object": "page",
        "entry": [
            {
                "id": "1321208531075672",
                "messaging": [
                    {
                        "sender": {"id": "CUSTOMER_PSID_123"},
                        "recipient": {"id": "1321208531075672"},
                        "timestamp": 1797500000000,
                        "message": {
                            "mid": "E2E_MESSAGE_001",
                            "text": "What is the price of electric scooter?"
                        }
                    }
                ]
            }
        ]
    }

    body = json.dumps(payload).encode("utf-8")

    signature = hmac.new(
        app_secret.encode("utf-8"),
        body,
        hashlib.sha256
    ).hexdigest()

    headers = {
        "Content-Type": "application/json",
        "X-Hub-Signature-256": f"sha256={signature}"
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
        patch("app.main.APP_SECRET", app_secret),
        patch(
            "app.main.get_or_create_customer",
            return_value={"id": "customer-e2e"}
        ),
        patch(
            "app.main.get_or_create_conversation",
            return_value={"id": "conversation-e2e"}
        ),
        patch(
            "app.main.get_recent_conversation_history",
            return_value=[]
        ),
        patch(
            "app.main.save_message",
            side_effect=[
                {"duplicate": False, "message": {"id": "incoming-e2e"}},
                {"duplicate": False, "message": {"id": "outgoing-e2e"}}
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

        with TestClient(app) as client:

            response = client.post(
                "/webhooks/messenger",
                content=body,
                headers=headers
            )

        assert response.status_code == 200
        assert response.json()["events_count"] == 1
        assert response.json()["scheduled_count"] == 1

        mock_send.assert_awaited_once_with(
            page_id="1321208531075672",
            recipient_psid="CUSTOMER_PSID_123",
            message_text=expected_response
        )

    print("\nE2E WEBHOOK TEST PASSED!")
