
import asyncio
import uuid

import app.main as main_module

from app.services.database import supabase
from app.services.conversation_store import (
    get_recent_conversation_history,
)


# --------------------------------------------------
# MOCK MESSENGER
# --------------------------------------------------

sent_messages = []


async def fake_send_messenger_message(
    page_id: str,
    recipient_psid: str,
    message_text: str
):

    message_id = f"mock_{uuid.uuid4()}"

    sent_messages.append({
        "page_id": page_id,
        "recipient_psid": recipient_psid,
        "message_text": message_text,
        "message_id": message_id
    })

    print("\n========== MOCK MESSENGER ==========")
    print("Message:", message_text)

    return {
        "message_id": message_id
    }


# --------------------------------------------------
# MULTI-TURN TEST
# --------------------------------------------------

async def run_multi_turn_test():

    test_page_id = "TEST_MULTI_TURN"
    test_sender_id = f"TEST_{uuid.uuid4()}"

    customer_id = None
    conversation_id = None

    original_send_function = (
        main_module.send_messenger_message
    )

    test_messages = [
        "I want to buy an electric scooter.",
        "My budget is around 80000 to 100000.",
        "I travel around 60 km every day.",
        "Show me all available BU4 scooter models.",
        "Yes, I am interested."
    ]

    message_ids = [
        f"multi_turn_{uuid.uuid4()}"
        for _ in test_messages
    ]

    try:

        main_module.send_messenger_message = (
            fake_send_messenger_message
        )

        print("\n========== MULTI-TURN CONVERSATION TEST ==========")

        for index, customer_message in enumerate(test_messages):

            print("\n" + "=" * 60)
            print(f"TURN {index + 1}")
            print("CUSTOMER:", customer_message)

            event = {
                "page_id": test_page_id,
                "sender_id": test_sender_id,
                "message_text": customer_message,
                "message_id": message_ids[index],
                "timestamp": index + 1
            }

            # Process through the real application pipeline.
            await main_module.process_customer_message(event)

            # Fetch customer.
            customer_result = (
                supabase.table("customers")
                .select("*")
                .eq("page_id", test_page_id)
                .eq("facebook_psid", test_sender_id)
                .execute()
            )

            assert customer_result.data, "Customer not created"

            customer_id = customer_result.data[0]["id"]

            # Fetch conversation.
            conversation_result = (
                supabase.table("conversations")
                .select("*")
                .eq("customer_id", customer_id)
                .eq("page_id", test_page_id)
                .eq("status", "active")
                .execute()
            )

            assert conversation_result.data, "Conversation not created"

            conversation_id = conversation_result.data[0]["id"]

            # Fetch all messages.
            messages_result = (
                supabase.table("messages")
                .select("*")
                .eq("conversation_id", conversation_id)
                .execute()
            )

            records = messages_result.data or []

            incoming = [
                item for item in records
                if item["direction"] == "incoming"
            ]

            outgoing = [
                item for item in records
                if item["direction"] == "outgoing"
            ]

            # Verify current incoming message.
            current_incoming = [
                item for item in incoming
                if item.get("meta_message_id") == message_ids[index]
            ]

            assert len(current_incoming) == 1, (
                f"Turn {index + 1}: Incoming message missing or duplicated"
            )

            assert (
                current_incoming[0]["processing_status"] == "completed"
            ), (
                f"Turn {index + 1}: Incoming message not completed"
            )

            print("PASS: Incoming message completed")

            # Verify outgoing response.
            assert len(outgoing) == index + 1, (
                f"Turn {index + 1}: Expected "
                f"{index + 1} outgoing messages, got {len(outgoing)}"
            )

            print("PASS: Outgoing response saved")

            # Verify completed conversation history.
            history = get_recent_conversation_history(
                conversation_id=conversation_id,
                limit=20
            )

            user_messages = [
                item["content"]
                for item in history
                if item["role"] == "user"
            ]

            assistant_messages = [
                item["content"]
                for item in history
                if item["role"] == "assistant"
            ]

            assert len(user_messages) == index + 1, (
                f"Turn {index + 1}: Previous customer messages missing"
            )

            assert len(assistant_messages) == index + 1, (
                f"Turn {index + 1}: Previous AI responses missing"
            )

            for previous_message in test_messages[:index + 1]:

                assert previous_message in user_messages, (
                    f"Conversation history missing: {previous_message}"
                )

            print("PASS: Previous customer messages retained")
            print("PASS: Previous assistant responses retained")

            print("Current history message count:", len(history))


                # --------------------------------------------------
        # FINAL LEAD VERIFICATION
        # --------------------------------------------------

        print("\n========== FINAL LEAD VERIFICATION ==========")

        lead_result = (
            supabase.table("leads")
            .select("*")
            .eq("conversation_id", conversation_id)
            .execute()
        )

        assert lead_result.data, "Lead record not created"

        lead = lead_result.data[0]

        print("Purchase intent:", lead.get("purchase_intent"))
        print("Budget minimum:", lead.get("budget_min"))
        print("Budget maximum:", lead.get("budget_max"))
        print("Daily distance:", lead.get("daily_distance_km"))
        print("Lead score:", lead.get("lead_score"))
        print("Lead temperature:", lead.get("lead_temperature"))

        assert lead.get("purchase_intent") is True, (
            "Purchase intent was not saved"
        )

        assert lead.get("budget_min") == 80000, (
            "Incorrect minimum budget"
        )

        assert lead.get("budget_max") == 100000, (
            "Incorrect maximum budget"
        )

        assert float(lead.get("daily_distance_km")) == 60, (
            "Incorrect daily travel distance"
        )

        assert lead.get("lead_score") == 50, (
            "Incorrect lead score"
        )

        assert lead.get("lead_temperature") == "warm", (
            "Incorrect lead temperature"
        )

        print("PASS: All lead qualification data verified")

        # --------------------------------------------------
        # FINAL CONVERSATION VERIFICATION
        # --------------------------------------------------

        print("\n========== FINAL VERIFICATION ==========")

        assert len(sent_messages) == len(test_messages), (
            "Incorrect Messenger response count"
        )

        print("PASS: All Messenger responses sent through mock")

        final_history = get_recent_conversation_history(
            conversation_id=conversation_id,
            limit=20
        )

        assert len(final_history) == 10, (
            f"Expected 10 history records, got {len(final_history)}"
        )

        print("PASS: All 10 conversation records available")

        # Verify alternating conversation roles.
        expected_roles = [
            role
            for _ in test_messages
            for role in ("user", "assistant")
        ]

        actual_roles = [
            item["role"]
            for item in final_history
        ]

        assert actual_roles == expected_roles, (
            "Conversation role sequence is incorrect"
        )

        print("PASS: Conversation role ordering correct")

        print("\n========================================")
        print("ALL MULTI-TURN CONVERSATION TESTS PASSED!")
        print("========================================")

    finally:

        # Restore original Messenger function.
        main_module.send_messenger_message = original_send_function

        # Cleanup database records.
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
    asyncio.run(run_multi_turn_test())
