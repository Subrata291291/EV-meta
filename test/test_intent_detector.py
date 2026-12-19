
import asyncio

from app.services.agent_state import AgentState
from app.services.intent_detector import intent_detection_node


async def main():
    test_messages = [
        "Which electric scooters do you have?",
        "What is the price of BU Star?",
        "I travel around 35 km every day.",
        "Can I book a test ride?",
        "I want to speak with your showroom manager.",
    ]

    for message in test_messages:
        state: AgentState = {
            "customer_message": message,
            "conversation_history": [],
            "errors": [],
        }

        result = await intent_detection_node(state)

        print("\nCustomer:", message)
        print("Intent:", result.get("intent"))
        print("Confidence:", result.get("intent_confidence"))
        print("Sentiment:", result.get("sentiment"))
        print("Extracted data:", result.get("extracted_data"))
        print("Human handoff:", result.get("should_handoff"))


if __name__ == "__main__":
    asyncio.run(main())
