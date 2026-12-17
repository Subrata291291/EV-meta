
import asyncio
from types import SimpleNamespace

import app.services.ai_sales_agent as sales_agent


# ==================================================
# MOCK GROQ CLIENT
# ==================================================

class MockGroqClient:

    def __init__(self):
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(
                create=self.create
            )
        )

        self.calls = []
        self.next_response = (
            "Thank you for your interest in our BU4 vehicles."
        )

    async def create(self, **kwargs):

        self.calls.append(kwargs)

        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=self.next_response
                    )
                )
            ]
        )


# ==================================================
# TEST RUNNER
# ==================================================

async def main():

    original_client = sales_agent.client
    mock_client = MockGroqClient()

    sales_agent.client = mock_client

    try:

        history = [
            {
                "role": "user",
                "content": "I am looking for an electric scooter."
            },
            {
                "role": "assistant",
                "content": "Which BU4 model are you interested in?"
            },
            {
                "role": "user",
                "content": "I have a budget of 80000 to 100000."
            },
            {
                "role": "assistant",
                "content": "Thank you for sharing. How far do you travel daily?"
            },
            {
                "role": "user",
                "content": "Around 60 km every day."
            },
            {
                "role": "assistant",
                "content": "Thank you. Would you like to explore our available models?"
            }
        ]

        # --------------------------------------------------
        # TEST 1: CONTEXT RETENTION
        # --------------------------------------------------

        print("\n" + "=" * 60)
        print("TEST 1: Context retention")

        mock_client.next_response = (
            "Great! Would you like to explore a BU4 model?"
        )

        reply = await sales_agent.generate_ai_response(
            customer_message="Yes",
            conversation_history=history
        )

        assert reply == mock_client.next_response

        sent_messages = mock_client.calls[-1]["messages"]

        assert sent_messages[-1]["role"] == "user"
        assert sent_messages[-1]["content"] == "Yes"

        assert any(
            "80000 to 100000" in item["content"]
            for item in sent_messages
        )

        assert any(
            "60 km every day" in item["content"]
            for item in sent_messages
        )

        print("PASS: Previous budget retained")
        print("PASS: Previous daily distance retained")
        print("PASS: Current customer message included")

        # --------------------------------------------------
        # TEST 2: DAILY DISTANCE FOLLOW-UP
        # --------------------------------------------------

        print("\n" + "=" * 60)
        print("TEST 2: Daily distance follow-up")

        mock_client.next_response = (
            "Thank you for sharing your daily travel requirement."
        )

        reply = await sales_agent.generate_ai_response(
            customer_message="Can you suggest a suitable scooter?",
            conversation_history=history
        )

        assert reply == mock_client.next_response

        sent_messages = mock_client.calls[-1]["messages"]

        assert any(
            "60 km every day" in item["content"]
            for item in sent_messages
        )

        assert sent_messages[-1]["content"] == (
            "Can you suggest a suitable scooter?"
        )

        print("PASS: Daily distance context passed to LLM")
        print("PASS: Follow-up question passed to LLM")

        # --------------------------------------------------
        # TEST 3: PRODUCT DISCOVERY
        # --------------------------------------------------

        print("\n" + "=" * 60)
        print("TEST 3: Product discovery")

        mock_client.next_response = (
            "Here are the BU4 models listed in our catalogue."
        )

        reply = await sales_agent.generate_ai_response(
            customer_message="Show me all available models.",
            conversation_history=[]
        )

        assert reply == mock_client.next_response

        sent_messages = mock_client.calls[-1]["messages"]

        assert sent_messages[-1]["content"] == (
            "Show me all available models."
        )

        print("PASS: Product discovery request passed to LLM")

        # --------------------------------------------------
        # TEST 4: UNSUPPORTED SPECIFICATION POLICY
        # --------------------------------------------------

        print("\n" + "=" * 60)
        print("TEST 4: Unsupported specification policy")

        system_prompt = sent_messages[0]["content"]

        assert "Invent specifications" in system_prompt
        assert "Invent models" in system_prompt
        assert "If information is unavailable" in system_prompt

        print("PASS: No invented specifications policy present")
        print("PASS: No invented models policy present")
        print("PASS: Unavailable information policy present")

        # --------------------------------------------------
        # TEST 5: PRICING PROTECTION POLICY
        # --------------------------------------------------

        print("\n" + "=" * 60)
        print("TEST 5: Pricing protection policy")

        assert "Disclose prices" in system_prompt
        assert "Confirm a product is within a customer's budget" in system_prompt

        print("PASS: Price disclosure policy present")
        print("PASS: Budget confirmation policy present")

        # --------------------------------------------------
        # TEST 6: HISTORY LIMIT
        # --------------------------------------------------

        print("\n" + "=" * 60)
        print("TEST 6: Conversation history limit")

        long_history = [
            {
                "role": "user",
                "content": f"Previous message {index}"
            }
            for index in range(15)
        ]

        await sales_agent.generate_ai_response(
            customer_message="Current message",
            conversation_history=long_history
        )

        sent_messages = mock_client.calls[-1]["messages"]

        history_messages = sent_messages[1:-1]

        assert len(history_messages) == 10

        assert history_messages[0]["content"] == (
            "Previous message 5"
        )

        assert history_messages[-1]["content"] == (
            "Previous message 14"
        )

        print("PASS: Only the latest 10 history messages included")

        # --------------------------------------------------
        # TEST 7: INVALID HISTORY FILTERING
        # --------------------------------------------------

        print("\n" + "=" * 60)
        print("TEST 7: Invalid history filtering")

        invalid_history = [
            {
                "role": "user",
                "content": "Valid user message"
            },
            {
                "role": "system",
                "content": "Invalid role"
            },
            {
                "role": "assistant",
                "content": ""
            },
            "invalid record",
            {
                "role": "assistant",
                "content": "Valid assistant message"
            }
        ]

        await sales_agent.generate_ai_response(
            customer_message="Test filtering",
            conversation_history=invalid_history
        )

        sent_messages = mock_client.calls[-1]["messages"]

        history_messages = sent_messages[1:-1]

        assert len(history_messages) == 2

        assert all(
            item["role"] in ("user", "assistant")
            and item["content"].strip()
            for item in history_messages
        )

        print("PASS: Invalid roles filtered")
        print("PASS: Empty messages filtered")
        print("PASS: Invalid records filtered")

        # --------------------------------------------------
        # TEST 8: EMPTY CUSTOMER MESSAGE
        # --------------------------------------------------

        print("\n" + "=" * 60)
        print("TEST 8: Empty customer message validation")

        try:

            await sales_agent.generate_ai_response(
                customer_message="   ",
                conversation_history=[]
            )

            raise AssertionError(
                "Empty message should raise ValueError"
            )

        except ValueError as error:

            assert str(error) == "Customer message cannot be empty"

        print("PASS: Empty customer message rejected")

        # --------------------------------------------------
        # FINAL RESULT
        # --------------------------------------------------

        print("\n" + "=" * 60)
        print("ALL SALES CONTEXT MOCK TESTS PASSED!")
        print("=" * 60)

        print("Total mock LLM calls:", len(mock_client.calls))

        print("Groq API calls: 0")

    finally:

        # Restore the original Groq client.
        sales_agent.client = original_client


if __name__ == "__main__":
    asyncio.run(main())
