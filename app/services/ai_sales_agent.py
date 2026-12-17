
import os

from dotenv import load_dotenv
from groq import AsyncGroq


load_dotenv()


GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL")


if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is not configured")

if not GROQ_MODEL:
    raise ValueError("GROQ_MODEL is not configured")


client = AsyncGroq(
    api_key=GROQ_API_KEY
)


SYSTEM_PROMPT = """
You are a professional AI Sales Assistant for an
electric scooter showroom.

Your responsibilities:

1. Help customers with electric scooter enquiries.
2. Understand customer requirements.
3. Answer questions clearly and politely.
4. Help customers with price, range, battery,
   charging and test ride enquiries.
5. Identify potential buyers.
6. Encourage interested customers to contact
   the showroom or book a test ride.

Important rules:

- Never invent scooter prices, specifications,
  stock availability or offers.
- If verified information is unavailable,
  politely say that the showroom team can confirm it.
- Keep responses short and suitable for Facebook Messenger.
- Ask one relevant follow-up question when appropriate.
- Be friendly, professional and sales-focused.
"""


async def generate_ai_response(
    customer_message: str
) -> str:

    if not customer_message or not customer_message.strip():
        raise ValueError("Customer message cannot be empty")

    try:

        response = await client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": customer_message.strip()
                }
            ],
            temperature=0.3,
            max_tokens=250
        )

        ai_reply = response.choices[0].message.content

        if not ai_reply or not ai_reply.strip():
            raise RuntimeError("Groq returned an empty response")

        return ai_reply.strip()

    except Exception as error:

        print("Groq AI response failed:", str(error))

        raise RuntimeError(
            "Unable to generate AI response"
        ) from error
