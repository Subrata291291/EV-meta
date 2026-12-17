
import asyncio

from app.services.ai_sales_agent import generate_ai_response


async def main():

    customer_message = "Hello, I want to buy an electric scooter."

    reply = await generate_ai_response(customer_message)

    print("\n========== AI SALES AGENT RESPONSE ==========")
    print(reply)


if __name__ == "__main__":
    asyncio.run(main())
