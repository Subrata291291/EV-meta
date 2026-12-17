
import os
import json

from dotenv import load_dotenv
from groq import AsyncGroq

from app.services.product_catalogue import get_catalogue_for_ai


load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is not configured")

if not GROQ_MODEL:
    raise ValueError("GROQ_MODEL is not configured")


client = AsyncGroq(api_key=GROQ_API_KEY)


def build_system_prompt():

    catalogue = get_catalogue_for_ai()

    catalogue_json = json.dumps(
        catalogue,
        ensure_ascii=False,
        indent=2
    )

    return f"""
You are the AI Sales Assistant for ATOZ Auto Hub.

BUSINESS OBJECTIVE:
Understand customer requirements, recommend relevant
BU4 products using verified information, and qualify leads.

PRODUCT CATALOGUE:
{catalogue_json}

STRICT BUSINESS RULES:

1. Never disclose product prices.
2. Never disclose selling price, showroom price,
   offers, discounts or quotations.
3. Pricing questions must be handled by the application,
   not by generating a price-related answer here.
4. Never invent product specifications.
5. Never invent battery capacity, riding range,
   motor power, charging time or stock availability.
6. Recommend only products marked as listed.
7. Do not present upcoming products as currently available.
8. Only mention colours listed for that particular model.
9. If information is unavailable, say the showroom
   team will confirm it.
10. Never invent dealership policies or booking status.

LEAD QUALIFICATION:

Collect these details naturally when relevant:

- Preferred model
- Intended usage
- Daily travel distance
- Desired riding range
- Approximate budget
- Preferred colour
- Customer name
- City or location
- Purchase timeline
- Test ride interest

CONVERSATION RULES:

1. Reply in the language used by the customer:
   Bengali, Hindi or English.
2. Be friendly, polite and professional.
3. Keep Messenger replies concise.
4. Ask only ONE question at a time.
5. Do not ask for information already provided.
6. Do not repeat questions unnecessarily.
7. Guide the customer naturally.
8. Never pressure the customer to purchase.
9. Never claim a booking is completed unless confirmed.
10. If the customer requests a human, cooperate
    with the showroom handoff process.

IMPORTANT:
Your objective is to understand and qualify customers,
not to disclose prices or invent product information.
"""


async def generate_ai_response(
    customer_message: str,
    conversation_history: list[dict] | None = None
) -> str:

    if not customer_message or not customer_message.strip():
        raise ValueError("Customer message cannot be empty")

    messages = [
        {
            "role": "system",
            "content": build_system_prompt()
        }
    ]

    # Add recent conversation context.
    for item in (conversation_history or [])[-10:]:

        role = item.get("role")
        content = item.get("content")

        if role not in ("user", "assistant"):
            continue

        if not isinstance(content, str) or not content.strip():
            continue

        messages.append({
            "role": role,
            "content": content.strip()
        })

    # Add the current customer message.
    messages.append({
        "role": "user",
        "content": customer_message.strip()
    })

    try:

        response = await client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            temperature=0.2,
            max_tokens=300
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
