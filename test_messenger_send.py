
import asyncio
from unittest.mock import patch, AsyncMock, MagicMock

from app.messenger import send_messenger_message


async def test_send_message():

    # Mock HTTP response
    mock_response = MagicMock()
    mock_response.is_error = False
    mock_response.json.return_value = {
        "recipient_id": "CUSTOMER_PSID_123",
        "message_id": "MOCK_MESSAGE_123"
    }

    # Mock HTTP client
    mock_client = AsyncMock()
    mock_client.post.return_value = mock_response

    with patch(
        "app.messenger.httpx.AsyncClient"
    ) as mock_client_class:

        mock_client_class.return_value.__aenter__.return_value = mock_client

        result = await send_messenger_message(
            page_id="1321208531075672",
            recipient_psid="CUSTOMER_PSID_123",
            message_text="Hello! Welcome to our EV showroom."
        )

        print("========== MOCK SEND API TEST ==========")
        print("API Result:", result)

        assert result["recipient_id"] == "CUSTOMER_PSID_123"
        assert result["message_id"] == "MOCK_MESSAGE_123"

        # Verify API request
        mock_client.post.assert_awaited_once()

        print("\nMOCK SEND API TEST PASSED!")


asyncio.run(test_send_message())
