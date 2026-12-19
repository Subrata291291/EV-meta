
import asyncio

from app.services.agent_graph import agent_graph


TEST_CASES = [
    {
        "message": "Show me all available models",
        "history": [],
        "expected_intent": "product_inquiry",
        "expected_action": "product_recommendation",
    },
    {
        "message": "Show me all available BU4 scooter models.",
        "history": [],
        "expected_intent": "product_inquiry",
        "expected_action": "product_recommendation",
    },
    {
        "message": "What is the price of BU Star?",
        "history": [],
        "expected_intent": "pricing_inquiry",
        "expected_action": "pricing_response",
    },
    {
        "message": "My budget is 80000",
        "history": [],
        "expected_intent": "usage_requirement",
        "expected_action": "lead_qualification",
    },
    {
        "message": "I travel 60 km every day",
        "history": [],
        "expected_intent": "usage_requirement",
        "expected_action": "lead_qualification",
    },
    {
        "message": "I want to buy an electric scooter.",
        "history": [],
        "expected_intent": "purchase_intent",
        "expected_action": "lead_qualification",
    },
    {
        "message": "Hello",
        "history": [],
        "expected_intent": "greeting",
        "expected_action": "general_response",
    },
    {
        "message": "I want to talk to a human",
        "history": [],
        "expected_intent": "human_handoff",
        "expected_action": "human_handoff",
    },
    {
        "message": "Yes, I am interested.",
        "history": [
            {
                "role": "assistant",
                "content": (
                    "Here are the BU4 vehicles listed in our catalogue. "
                    "Would you like to know more about any of these models?"
                ),
            }
        ],
        "expected_intent": "product_inquiry",
        "expected_action": "product_recommendation",
    },
]


async def main():

    print("\n========== DETERMINISTIC GRAPH TESTS ==========\n")

    for index, test in enumerate(TEST_CASES, start=1):

        result = await agent_graph.ainvoke({
            "customer_message": test["message"],
            "conversation_history": test["history"],
            "extracted_data": {},
            "errors": [],
        })

        # Verify detected intent.
        assert result["intent"] == test["expected_intent"], (
            f"Test {index}: Wrong intent for: {test['message']}. "
            f"Expected {test['expected_intent']}, "
            f"got {result['intent']}"
        )

        # Verify workflow action.
        assert result["next_action"] == test["expected_action"], (
            f"Test {index}: Wrong action for: {test['message']}. "
            f"Expected {test['expected_action']}, "
            f"got {result['next_action']}"
        )

        # Verify deterministic detection.
        assert result.get("detection_method") == "deterministic", (
            f"Test {index}: LLM was unexpectedly used for: "
            f"{test['message']}"
        )

        # Verify response.
        assert result.get("response"), (
            f"Test {index}: Empty response for: {test['message']}"
        )

        print(f"PASS {index}: {test['message']}")
        print(f"  Intent: {result['intent']}")
        print(f"  Action: {result['next_action']}")
        print(f"  Detection: {result['detection_method']}")
        print(f"  Response: {result['response'][:150]}")
        print()

    print("=" * 55)
    print("ALL DETERMINISTIC GRAPH TESTS PASSED!")
    print("=" * 55)


if __name__ == "__main__":
    asyncio.run(main())
