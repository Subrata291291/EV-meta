
import asyncio

from app.services.ai_sales_agent import generate_ai_response


async def main():

    test_messages = [
        "What electric scooters do you have?",

        "Which colours are available in BU Star?",

        "What is the price of BU Dodo?",

        "I need a scooter for daily commuting. "
        "My budget is around 80000 to 100000."
    ]

    for message in test_messages:

        print("\n" + "=" * 55)
        print("CUSTOMER:", message)

        reply = await generate_ai_response(message)

        print("AI:", reply)


if __name__ == "__main__":
    asyncio.run(main())
