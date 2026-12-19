
import asyncio
import uuid

import app.main as main_module
from app.services.database import supabase


# --------------------------------------------------
# TEST CONFIGURATION
# --------------------------------------------------

TEST_PAGE_ID = "TEST_PRICE_SECURITY"

CUSTOMER_MESSAGE = "Tell me more about BU Star."

FAKE_AI_RESPONSE = (
    "BU Star costs ₹75,000. "
    "It is available in several colours."
)

EXPECTED_SAFE_RESPONSE = (
    "Our showroom team will share the pricing "
    "details with you directly."
)


# --------------------------------------------------
# MOCK LANGGRAPH
# --------------------------------------------------

class FakeAgentGraph:

    async def ainvoke(self, state):

        print("\n========== MOCK AI AGENT ==========")
        print("Customer:", state["customer_message"])

        print("Simulated AI response:", FAKE_AI_RESPONSE)

        return {
            "intent": "product_inquiry",
            "intent_confidence": 0.99,
            "sentiment": "neutral",
            "extracted_data": {},
            "next_action": "product_recommendation",
            "should_handoff": False,
            "response": FAKE_AI_RESPONSE,
        }


# --------------------------------------------------
# MOCK MESSENGER
# --------------------------------------------------

sent_messages = []


async def fake_send_messenger_message(
    page_id: str,
    recipient_psid: str,
    message_text: str
):

    print("\n========== MOCK MESSENGER ==========")
    print("Page ID:", page_id)
    print("Recipient:", recipient_psid)
    print("Message:", message_text)

    sent_messages.append(message_text)

    return {
        "message_id": f"mock_{uuid.uuid4()}"
    }


# --------------------------------------------------
# PRICE LEAK INTEGRATION TEST
# --------------------------------------------------

async def run_price_leak_test():

    test_sender_id = f"TEST_{uuid.uuid4()}"
    test_message_id = f"price_test_{uuid.uuid4()}"

    customer_id = None
    conversation_id = None

    original_send_function = (
        main_module.send_messenger_message
    )

    original_agent_graph = main_module.agent_graph

    sent_messages.clear()

    try:

        # Replace real services with controlled mocks.
        main_module.send_messenger_message = (
            fake_send_messenger_message
        )

        main_module.agent_graph = FakeAgentGraph()

        event = {
            "page_id": TEST_PAGE_ID,
            "sender_id": test_sender_id,
            "message_text": CUSTOMER_MESSAGE,
            "message_id": test_message_id,
            "timestamp": 0,
        }

        print("\n========== PRICE LEAK SECURITY TEST ==========")

        # 1. Run the real application processing function.
        await main_module.process_customer_message(event)

        # 2. Verify customer.
        customer_result = (
            supabase.table("customers")
            .select("*")
            .eq("page_id", TEST_PAGE_ID)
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
            .eq("page_id", TEST_PAGE_ID)
            .execute()
        )

        assert conversation_result.data, "Conversation not created"

        conversation_id = conversation_result.data[0]["id"]

        print("PASS: Conversation created")

        # 4. Verify that Messenger received exactly one response.
        assert len(sent_messages) == 1, (
            f"Expected one Messenger response, got {len(sent_messages)}"
        )

        actual_response = sent_messages[0]

        assert actual_response == EXPECTED_SAFE_RESPONSE, (
            "PRICE LEAK DETECTED! "
            f"Unexpected Messenger response: {actual_response}"
        )

        print("PASS: Unsafe AI response replaced")
        print("PASS: Exact approved pricing response sent")

        # 5. Verify that the original price did not reach Messenger.
        assert "75,000" not in actual_response
        assert "₹" not in actual_response

        print("PASS: Currency amount blocked")
        print("PASS: Currency symbol blocked")

        # 6. Verify outgoing message in Supabase.
        messages_result = (
            supabase.table("messages")
            .select("*")
            .eq("conversation_id", conversation_id)
            .execute()
        )

        outgoing_messages = [
            message
            for message in messages_result.data
            if message["direction"] == "outgoing"
        ]

        assert len(outgoing_messages) == 1, (
            "Expected exactly one outgoing message"
        )

        saved_response = outgoing_messages[0]["content"]

        assert saved_response == EXPECTED_SAFE_RESPONSE, (
            "Unsafe response found in Supabase outgoing message"
        )

        print("PASS: Safe response saved in Supabase")

        # 7. Final result.
        print("\n========== SECURITY TEST RESULT ==========")
        print("Fake AI response:", FAKE_AI_RESPONSE)
        print("Actual Messenger response:", actual_response)

        print("\nALL PRICE LEAK INTEGRATION TESTS PASSED!")

    finally:

        # Restore original application services.
        main_module.send_messenger_message = (
            original_send_function
        )

        main_module.agent_graph = original_agent_graph

        # Cleanup test data.
        if not conversation_id and customer_id:

            conversation_result = (
                supabase.table("conversations")
                .select("id")
                .eq("customer_id", customer_id)
                .execute()
            )

            if conversation_result.data:
                conversation_id = conversation_result.data[0]["id"]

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
    asyncio.run(run_price_leak_test())
