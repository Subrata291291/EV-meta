
from app.services.conversation_store import (
    get_or_create_customer,
    get_or_create_conversation,
    save_message,
    claim_message_for_processing,
    update_message_status,
)


def main():

    customer = get_or_create_customer(
        page_id="TEST_PAGE_ATOMIC",
        sender_id="TEST_CUSTOMER_ATOMIC"
    )

    conversation = get_or_create_conversation(
        customer_id=customer["id"],
        page_id="TEST_PAGE_ATOMIC"
    )

    message = save_message(
        conversation_id=conversation["id"],
        content="Atomic claim test",
        direction="incoming",
        meta_message_id=None
    )

    message_id = message["message"]["id"]

    print("Message created:", message_id)
    print("Initial status:", message["message"]["processing_status"])

    # First claim should succeed.
    first_claim = claim_message_for_processing(message_id)

    assert first_claim is not None, "First claim should succeed"

    print("First claim:", first_claim)

    # Second claim should fail.
    second_claim = claim_message_for_processing(message_id)

    assert second_claim is None, "Second claim must be rejected"

    print("PASS: Duplicate claim rejected")

    # Complete the message.
    completed = update_message_status(
        message_id=message_id,
        status="completed"
    )

    assert completed["processing_status"] == "completed"

    print("PASS: Message completed")

    print("ALL ATOMIC CLAIM TESTS PASSED!")


if __name__ == "__main__":
    main()
