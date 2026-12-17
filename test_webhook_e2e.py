
import asyncio
import json
import hmac
import hashlib

from unittest.mock import patch, AsyncMock

from fastapi.testclient import TestClient
from app.main import app


APP_SECRET = "test_secret_for_e2e"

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
    APP_SECRET.encode("utf-8"),
    body,
    hashlib.sha256
).hexdigest()

headers = {
    "Content-Type": "application/json",
    "X-Hub-Signature-256": f"sha256={signature}"
}


def run_test():

    with patch("app.main.APP_SECRET", APP_SECRET), \
         patch(
             "app.main.send_messenger_message",
             new_callable=AsyncMock
         ) as mock_send:

        mock_send.return_value = {
            "recipient_id": "CUSTOMER_PSID_123",
            "message_id": "MOCK_REPLY_001"
        }

        with TestClient(app) as client:

            response = client.post(
                "/webhooks/messenger",
                content=body,
                headers=headers
            )

            print("========== E2E WEBHOOK TEST ==========")
            print("Status:", response.status_code)
            print("Response:", response.json())

            assert response.status_code == 200
            assert response.json()["events_count"] == 1
            assert response.json()["scheduled_count"] == 1

            mock_send.assert_awaited_once()

            print("\nE2E WEBHOOK TEST PASSED!")


run_test()
