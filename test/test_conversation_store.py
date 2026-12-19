
from uuid import uuid4

from app.services.database import supabase

from app.services.conversation_store import (
    get_or_create_customer,
    get_or_create_conversation,
    get_recent_conversation_history,
    save_message,
    claim_message_for_processing,
    update_message_status,
)


def run_test():

    test_page_id = f"TEST_PAGE_{uuid4().hex[:8]}"
    test_sender_id = f"TEST_USER_{uuid4().hex[:8]}"

    customer_id = None
    conversation_id = None

    try:

        # 1. Create customer
        customer = get_or_create_customer(
            page_id=test_page_id,
            sender_id=test_sender_id,
        )

        customer_id = customer["id"]

        print("Customer created:", customer_id)

        # 2. Create conversation
        conversation = get_or_create_conversation(
            customer_id=customer_id,
            page_id=test_page_id,
        )

        conversation_id = conversation["id"]

        print("Conversation created:", conversation_id)

        # 3. Save incoming message
        incoming = save_message(
            conversation_id=conversation_id,
            content="Hello, I want an electric scooter.",
            direction="incoming",
            meta_message_id=f"TEST_{uuid4().hex}",
        )

        assert incoming["saved"] is True
        assert incoming["duplicate"] is False

        incoming_id = incoming["message"]["id"]

        assert incoming["message"]["processing_status"] == "pending"

        print("PASS: Incoming message saved as pending")

        # 4. Claim message for processing
        claimed = claim_message_for_processing(
            message_id=incoming_id,
        )

        assert claimed is not None, (
            "Pending message could not be claimed"
        )

        assert claimed["processing_status"] == "processing"
        assert claimed["processing_attempts"] == 1

        print("PASS: Incoming message claimed for processing")

        # 5. Verify duplicate claim protection
        duplicate_claim = claim_message_for_processing(
            message_id=incoming_id,
        )

        assert duplicate_claim is None, (
            "Already claimed message was claimed again"
        )

        print("PASS: Duplicate processing claim rejected")

        # 6. Mark incoming message completed
        completed_incoming = update_message_status(
            message_id=incoming_id,
            status="completed",
        )

        assert completed_incoming["processing_status"] == "completed"
        assert completed_incoming["processing_attempts"] == 1
        assert completed_incoming["processed_at"] is not None

        print("PASS: Incoming message completed")

        # 7. Save outgoing message
        outgoing = save_message(
            conversation_id=conversation_id,
            content="Sure! What will be your daily usage?",
            direction="outgoing",
        )

        assert outgoing["saved"] is True
        assert outgoing["message"]["processing_status"] == "completed"

        print("PASS: Outgoing message saved")

        # 8. Test duplicate incoming message protection
        test_meta_id = f"TEST_DUP_{uuid4().hex}"

        first = save_message(
            conversation_id=conversation_id,
            content="Duplicate test message",
            direction="incoming",
            meta_message_id=test_meta_id,
        )

        second = save_message(
            conversation_id=conversation_id,
            content="Duplicate test message",
            direction="incoming",
            meta_message_id=test_meta_id,
        )

        assert first["saved"] is True
        assert second["duplicate"] is True

        print("PASS: Duplicate incoming message protection")

        # 9. Claim and complete duplicate-test message
        duplicate_message_id = first["message"]["id"]

        duplicate_message_claim = claim_message_for_processing(
            message_id=duplicate_message_id,
        )

        assert duplicate_message_claim is not None

        update_message_status(
            message_id=duplicate_message_id,
            status="completed",
        )

        print("PASS: Second incoming message processed")

        # 10. Load conversation history
        history = get_recent_conversation_history(
            conversation_id=conversation_id,
        )

        print("\nConversation history:")

        for message in history:
            print(message)

        assert len(history) == 3, (
            f"Expected 3 messages, got {len(history)}"
        )

        assert history[0]["role"] == "user"
        assert history[1]["role"] == "assistant"
        assert history[2]["role"] == "user"

        print("PASS: Conversation history")

        print("\n========================================")
        print("ALL CONVERSATION STORE TESTS PASSED!")
        print("========================================")

    finally:

        # Cleanup test records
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

        print("\nTest records cleaned up.")


if __name__ == "__main__":
    run_test()
