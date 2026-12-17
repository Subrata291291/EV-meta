
import os
import json

from groq import AsyncGroq
from dotenv import load_dotenv

from app.services.agent_state import AgentState

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL")

if not GROQ_API_KEY or not GROQ_MODEL:
    raise ValueError("GROQ_API_KEY or GROQ_MODEL is missing.")

client = AsyncGroq(api_key=GROQ_API_KEY)


INTENT_PROMPT = """
You are an intelligent intent detection engine for an EV showroom AI sales agent.

Analyze the customer's message and conversation history.

Identify the customer's primary intent.

Allowed intents:
- product_inquiry
- pricing_inquiry
- usage_requirement
- product_comparison
- test_ride
- purchase_intent
- availability_inquiry
- complaint
- human_handoff
- greeting
- general_question
- other

Allowed sentiments:
- positive
- neutral
- negative
- frustrated

Extract customer requirements when available:
- preferred_model
- preferred_colour
- intended_usage
- daily_distance_km
- desired_range_km
- budget_min
- budget_max
- location
- purchase_timeline
- test_ride_interest

Rules:
1. Understand meaning, not just keywords.
2. Use conversation history to understand incomplete messages.
3. Never invent missing customer information.
4. Use null when information is unavailable.
5. Do not confuse product price with customer budget.
6. If the customer asks for product price, classify as pricing_inquiry.
7. If the customer requests a human representative, classify as human_handoff.
8. Extract only information explicitly stated or clearly implied.
9. Return valid JSON only. No Markdown or explanations.

Return this exact JSON structure:
{
  "intent": "product_inquiry",
  "intent_confidence": 0.95,
  "sentiment": "positive",
  "extracted_data": {
    "preferred_model": null,
    "preferred_colour": null,
    "intended_usage": null,
    "daily_distance_km": null,
    "desired_range_km": null,
    "budget_min": null,
    "budget_max": null,
    "location": null,
    "purchase_timeline": null,
    "test_ride_interest": null
  },
  "should_handoff": false,
  "reason": "Brief explanation of detected intent"
}
"""


ALLOWED_INTENTS = {
    "product_inquiry",
    "pricing_inquiry",
    "usage_requirement",
    "product_comparison",
    "test_ride",
    "purchase_intent",
    "availability_inquiry",
    "complaint",
    "human_handoff",
    "greeting",
    "general_question",
    "other",
}

ALLOWED_SENTIMENTS = {
    "positive",
    "neutral",
    "negative",
    "frustrated",
}


async def intent_detection_node(state: AgentState) -> dict:
    customer_message = state.get("customer_message", "").strip()

    if not customer_message:
        return {
            "intent": "other",
            "intent_confidence": 0.0,
            "sentiment": "neutral",
            "extracted_data": {},
            "should_handoff": False,
            "errors": state.get("errors", []) + [
                "Customer message is empty."
            ],
        }

    history = state.get("conversation_history", [])

    messages = [
        {
            "role": "system",
            "content": INTENT_PROMPT,
        },
        {
            "role": "user",
            "content": json.dumps(
                {
                    "conversation_history": history[-10:],
                    "current_customer_message": customer_message,
                },
                ensure_ascii=False,
            ),
        },
    ]

    try:
        response = await client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            temperature=0.1,
            max_tokens=600,
            response_format={"type": "json_object"},
        )

        raw_result = response.choices[0].message.content

        if not raw_result:
            raise ValueError("Groq returned an empty response.")

        result = json.loads(raw_result)

        intent = result.get("intent", "other")
        sentiment = result.get("sentiment", "neutral")

        if intent not in ALLOWED_INTENTS:
            intent = "other"

        if sentiment not in ALLOWED_SENTIMENTS:
            sentiment = "neutral"

        confidence = float(
            result.get("intent_confidence", 0.0)
        )
        confidence = max(0.0, min(1.0, confidence))

        extracted_data = result.get("extracted_data", {})

        if not isinstance(extracted_data, dict):
            extracted_data = {}

        should_handoff = (
            intent == "human_handoff"
            or result.get("should_handoff") is True
        )

        return {
            "intent": intent,
            "intent_confidence": confidence,
            "sentiment": sentiment,
            "extracted_data": extracted_data,
            "should_handoff": should_handoff,
        }

    except Exception as e:
        return {
            "intent": "other",
            "intent_confidence": 0.0,
            "sentiment": "neutral",
            "extracted_data": {},
            "should_handoff": False,
            "errors": state.get("errors", []) + [
                f"Intent detection failed: {str(e)}"
            ],
        }
