
import asyncio
from unittest.mock import patch, AsyncMock, MagicMock

from app.messenger import send_messenger_message


def test_send_message():

    mock_response = MagicMock()
    mock_response.is_error = False
    mock_response.json.return_value = {
        "recipient_id": "CUSTOMER_PSID_123",
        "message_id": "MOCK_MESSAGE_123"
    }

    mock_client = AsyncMock()
    mock_client.post.return_value = mock_response

    async def run_test():

        with patch(
            "app.messenger.get_page_access_token",
            return_value="CI_DUMMY_PAGE_TOKEN"
        ), patch(
            "app.messenger.httpx.AsyncClient"
        ) as mock_client_class:

            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await send_messenger_message(
                page_id="1321208531075672",
                recipient_psid="CUSTOMER_PSID_123",
                message_text="Hello! Welcome to our EV showroom."
            )

            assert result["recipient_id"] == "CUSTOMER_PSID_123"
            assert result["message_id"] == "MOCK_MESSAGE_123"

            mock_client.post.assert_awaited_once()

    asyncio.run(run_test())

    print("\nMOCK SEND API TEST PASSED!")
