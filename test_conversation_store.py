
from uuid import uuid4

from app.services.database import supabase
from app.services.conversation_store import (
    get_or_create_customer,
    get_or_create_conversation,
    get_recent_conversation_history,
    save_message
)


def run_test():

    # Unique test identity
    test_page_id = f"TEST_PAGE_{uuid4().hex[:8]}"
    test_sender_id = f"TEST_USER_{uuid4().hex[:8]}"

    customer_id = None
    conversation_id = None

    try:
        # 1. Create customer
        customer = get_or_create_customer(
            page_id=test_page_id,
            sender_id=test_sender_id
        )

        customer_id = customer["id"]

        print("Customer created:", customer_id)

        # 2. Create conversation
        conversation = get_or_create_conversation(
            customer_id=customer_id,
            page_id=test_page_id
        )

        conversation_id = conversation["id"]

        print("Conversation created:", conversation_id)

        # 3. Save incoming message
        incoming = save_message(
            conversation_id=conversation_id,
            content="Hello, I want an electric scooter.",
            direction="incoming",
            meta_message_id=f"TEST_{uuid4().hex}"
        )

        assert incoming["saved"] is True
        assert incoming["duplicate"] is False

        print("Incoming message saved")

        # 4. Save outgoing message
        outgoing = save_message(
            conversation_id=conversation_id,
            content="Sure! What will be your daily usage?",
            direction="outgoing"
        )

        assert outgoing["saved"] is True

        print("Outgoing message saved")

        # 5. Test duplicate protection
        test_meta_id = f"TEST_DUP_{uuid4().hex}"

        first = save_message(
            conversation_id=conversation_id,
            content="Duplicate test message",
            direction="incoming",
            meta_message_id=test_meta_id
        )

        second = save_message(
            conversation_id=conversation_id,
            content="Duplicate test message",
            direction="incoming",
            meta_message_id=test_meta_id
        )

        assert first["saved"] is True
        assert second["duplicate"] is True

        print("Duplicate protection passed")

        # 6. Load conversation history
        history = get_recent_conversation_history(
            conversation_id=conversation_id
        )

        print("\nConversation history:")

        for message in history:
            print(message)

        assert len(history) == 3
        assert history[0]["role"] == "user"
        assert history[1]["role"] == "assistant"

        print("\nAll conversation store tests passed!")

    finally:

        # Clean up test records
        if conversation_id:

            supabase.table("messages").delete().eq(
                "conversation_id", conversation_id
            ).execute()

            supabase.table("conversations").delete().eq(
                "id", conversation_id
            ).execute()

        if customer_id:

            supabase.table("customers").delete().eq(
                "id", customer_id
            ).execute()

        print("Test records cleaned up.")


if __name__ == "__main__":
    run_test()
