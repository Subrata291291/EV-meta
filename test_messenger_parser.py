
from app.main import extract_messenger_events


# Simulated Facebook Messenger webhook payload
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


events = extract_messenger_events(sample_payload)


print("========== PARSER TEST ==========")
print("Total Events:", len(events))

for event in events:
    print("\nPage ID:", event["page_id"])
    print("Customer PSID:", event["sender_id"])
    print("Message:", event["message_text"])
    print("Message ID:", event["message_id"])
    print("Timestamp:", event["timestamp"])


# Basic assertions
assert len(events) == 1
assert events[0]["page_id"] == "1321208531075672"
assert events[0]["sender_id"] == "CUSTOMER_PSID_123"
assert events[0]["message_text"] == "What is the price of electric scooter?"

print("\nPARSER TEST PASSED!")
