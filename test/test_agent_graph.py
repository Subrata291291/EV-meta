
import asyncio

from app.services.agent_graph import agent_graph


async def main():
    test_messages = [
        "Which electric scooters do you have?",
        "What is the price of BU Star?",
        "I travel 35 km every day.",
        "Can I book a test ride?",
        "I want to speak with your showroom manager.",
        "Hello, how are you?"
    ]

    for message in test_messages:
        result = await agent_graph.ainvoke({
            "customer_message": message,
            "conversation_history": [],
            "errors": []
        })

        print("\nCustomer:", message)
        print("Intent:", result.get("intent"))
        print("Next action:", result.get("next_action"))
        print("Route reason:", result.get("route_reason"))
        print("Human handoff:", result.get("should_handoff", False))


if __name__ == "__main__":
    asyncio.run(main())
