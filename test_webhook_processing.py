
import asyncio
from unittest.mock import patch, AsyncMock

from app.main import process_customer_message


async def test_webhook_processing():

    sample_event = {
        "page_id": "1321208531075672",
        "sender_id": "CUSTOMER_PSID_123",
        "recipient_id": "1321208531075672",
        "message_text": "What is the price of electric scooter?",
        "message_id": "TEST_MESSAGE_001",
        "timestamp": 1797500000000
    }

    mock_result = {
        "recipient_id": "CUSTOMER_PSID_123",
        "message_id": "MOCK_REPLY_001"
    }

    with patch(
        "app.main.send_messenger_message",
        new_callable=AsyncMock
    ) as mock_send:

        mock_send.return_value = mock_result

        await process_customer_message(sample_event)

        mock_send.assert_awaited_once_with(
            page_id="1321208531075672",
            recipient_psid="CUSTOMER_PSID_123",
            message_text=(
                "Hello! Welcome to our EV showroom. "
                "Thank you for contacting us. "
                "How can we help you today?"
            )
        )

    print("\nWEBHOOK PROCESSING TEST PASSED!")


asyncio.run(test_webhook_processing())
