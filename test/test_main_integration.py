
import asyncio
import uuid

import app.main as main_module
from app.services.database import supabase


# --------------------------------------------------
# MOCK MESSENGER
# --------------------------------------------------

async def fake_send_messenger_message(
    page_id: str,
    recipient_psid: str,
    message_text: str
):
    print("\n========== MOCK MESSENGER ==========")
    print("Page ID:", page_id)
    print("Recipient:", recipient_psid)
    print("Message:", message_text)

    return {
        "message_id": f"mock_{uuid.uuid4()}"
    }


# --------------------------------------------------
# MAIN INTEGRATION TEST
# --------------------------------------------------

async def run_integration_test():

    test_page_id = "TEST_FULL_PIPELINE"
    test_sender_id = f"TEST_{uuid.uuid4()}"
    test_message_id = f"test_{uuid.uuid4()}"

    customer_id = None
    conversation_id = None

    original_send_function = (
        main_module.send_messenger_message
    )

    try:
        main_module.send_messenger_message = (
            fake_send_messenger_message
        )

        event = {
            "page_id": test_page_id,
            "sender_id": test_sender_id,
            "message_text": (
                "I travel 35 km every day and "
                "I am interested in BU Star."
            ),
            "message_id": test_message_id,
            "timestamp": 0
        }

        print("\n========== FULL PIPELINE TEST ==========")

        # 1. Process message through the real application flow.
        await main_module.process_customer_message(event)

        # 2. Verify customer.
        customer_result = (
            supabase.table("customers")
            .select("*")
            .eq("page_id", test_page_id)
            .eq("facebook_psid", test_sender_id)
            .execute()
        )

        assert customer_result.data, "Customer not created"

        customer_id = customer_result.data[0]["id"]

        print("\nPASS: Customer created")

        # 3. Verify conversation.
        conversation_result = (
            supabase.table("conversations")
            .select("*")
            .eq("customer_id", customer_id)
            .eq("page_id", test_page_id)
            .execute()
        )

        assert conversation_result.data, "Conversation not created"

        conversation_id = conversation_result.data[0]["id"]

        print("PASS: Conversation created")

        # 4. Verify messages.
        messages_result = (
            supabase.table("messages")
            .select("*")
            .eq("conversation_id", conversation_id)
            .execute()
        )

        messages = messages_result.data

        incoming_messages = [
            item for item in messages
            if item["direction"] == "incoming"
        ]

        outgoing_messages = [
            item for item in messages
            if item["direction"] == "outgoing"
        ]

        assert any(
            item["meta_message_id"] == test_message_id
            for item in incoming_messages
        ), "Incoming message not saved"

        print("PASS: Incoming message saved")

        assert outgoing_messages, "Outgoing message not saved"

        assert any(
            item.get("meta_message_id", "").startswith("mock_")
            for item in outgoing_messages
            if item.get("meta_message_id")
        ), "Mock Messenger message ID not saved"

        print("PASS: Mock Messenger response saved")

        # 5. Verify lead.
        lead_result = (
            supabase.table("leads")
            .select("*")
            .eq("conversation_id", conversation_id)
            .execute()
        )

        assert len(lead_result.data) == 1, (
            "Expected exactly one lead"
        )

        lead = lead_result.data[0]

        print("\n========== FINAL LEAD ==========")

        for key, value in lead.items():
            print(f"{key}: {value}")

        # 6. Verify extracted information.
        assert lead["preferred_model"].lower() == "bu star"

        assert float(lead["daily_distance_km"]) == 35

        print("\nPASS: Preferred model extracted")
        print("PASS: Daily distance extracted")

                # Verify incoming message processing status.
        completed_incoming = [
            item for item in incoming_messages
            if item.get("meta_message_id") == test_message_id
        ]

        assert len(completed_incoming) == 1

        assert completed_incoming[0]["processing_status"] == "completed"

        print("PASS: Incoming message marked completed")

        # Verify deterministic response content.
        outgoing_text = outgoing_messages[-1]["content"]

        assert "35 km" not in outgoing_text.lower() or (
            "travel requirement" in outgoing_text.lower()
        )

        print("PASS: Deterministic response saved")

        # 7. Verify lead scoring.
        assert lead["lead_score"] == 20, (
            f"Expected score 20, got {lead['lead_score']}"
        )

        assert lead["lead_temperature"] == "cold", (
            f"Expected cold, got {lead['lead_temperature']}"
        )

        assert lead["purchase_intent"] is False, (
            "Unexpected purchase intent"
        )

        print("PASS: Lead score calculated")
        print("PASS: Lead temperature classified")
        print("PASS: Purchase intent correctly preserved as False")

        print("\n========================================")
        print("ALL FULL PIPELINE TESTS PASSED!")
        print("========================================")

    finally:

        # Restore real Messenger function.
        main_module.send_messenger_message = original_send_function

        # Cleanup test data.
        if conversation_id:

            supabase.table("messages").delete().eq(
                "conversation_id", conversation_id
            ).execute()

            supabase.table("leads").delete().eq(
                "conversation_id", conversation_id
            ).execute()

            supabase.table("conversations").delete().eq(
                "id", conversation_id
            ).execute()

        if customer_id:

            supabase.table("customers").delete().eq(
                "id", customer_id
            ).execute()

        print("\nTest cleanup completed.")


if __name__ == "__main__":
    asyncio.run(run_integration_test())
