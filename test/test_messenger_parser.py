
from app.main import extract_messenger_events


def get_sample_events():
    sample_payload = {
        "object": "page",
        "entry": [
            {
                "id": "1321208531075672",
                "messaging": [
                    {
                        "sender": {
                            "id": "CUSTOMER_PSID_123"
                        },
                        "recipient": {
                            "id": "1321208531075672"
                        },
                        "timestamp": 1797500000000,
                        "message": {
                            "mid": "MESSAGE_ID_123",
                            "text": "What is the price of electric scooter?"
                        }
                    }
                ]
            }
        ]
    }

    return extract_messenger_events(sample_payload)


def test_messenger_event_count():
    events = get_sample_events()

    assert len(events) == 1


def test_messenger_page_id_extraction():
    events = get_sample_events()

    assert events[0]["page_id"] == "1321208531075672"


def test_customer_psid_extraction():
    events = get_sample_events()

    assert events[0]["sender_id"] == "CUSTOMER_PSID_123"


def test_customer_message_extraction():
    events = get_sample_events()

    assert events[0]["message_text"] == (
        "What is the price of electric scooter?"
    )


def test_messenger_message_id_extraction():
    events = get_sample_events()

    assert events[0]["message_id"] == "MESSAGE_ID_123"


def test_messenger_timestamp_extraction():
    events = get_sample_events()

    assert events[0]["timestamp"] == 1797500000000
