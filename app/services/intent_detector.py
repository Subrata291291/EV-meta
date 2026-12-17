
import os
import re
import json
from typing import Any

from groq import AsyncGroq
from dotenv import load_dotenv

from app.services.agent_state import AgentState
from app.services.product_catalogue import (
    build_model_list_response,
    get_all_colours,
    is_colour_available_for_model,
)


load_dotenv()


# ==================================================
# RESPONSE CONSTANTS
# ==================================================

PRICE_RESPONSE = (
    "Our showroom team will share the pricing details with you directly."
)

TEST_RIDE_RESPONSE = (
    "Certainly! Our showroom team can help you arrange "
    "a test ride. May I know your preferred location?"
)

HANDOFF_RESPONSE = (
    "I can help you with your request. "
    "Please contact the ATOZ Auto Hub showroom directly "
    "for assistance from our team."
)

GREETING_RESPONSE = (
    "Hello! Welcome to ATOZ Auto Hub. "
    "How can I help you explore our BU4 electric vehicles?"
)

PURCHASE_RESPONSE = (
    "Certainly! I can help you explore our BU4 electric vehicles. "
    "Which model are you interested in?"
)

CONTEXTUAL_INTEREST_RESPONSE = (
    "Great! I'd be happy to help you explore our models. "
    "Which BU4 model would you like to know more about?"
)


# ==================================================
# LLM CONFIGURATION
# ==================================================

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

groq_client = (
    AsyncGroq(api_key=GROQ_API_KEY)
    if GROQ_API_KEY
    else None
)


# ==================================================
# LLM INTENT PROMPT
# ==================================================

INTENT_PROMPT = """
You are an intent detection and customer information extraction
system for ATOZ Auto Hub, a BU4 electric vehicle dealership.

Your task is to understand the customer's latest message using
the complete conversation history.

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

Rules:

1. Never invent product specifications, availability, stock,
   range, battery details, or other vehicle information.

2. Never provide, estimate, confirm, compare, or reveal any
   product price, selling price, showroom price, quotation,
   offer, or discount.

3. If the customer asks about price, identify pricing_inquiry.
   The application will provide the approved fixed response.

4. You may extract the customer's approximate budget.
   Never compare that budget with product prices.

5. Extract customer preferences only when explicitly stated.

6. Identify purchase intent when the customer clearly expresses
   an intention to buy or purchase.

7. A generic affirmative such as "yes" must be interpreted
   using conversation history, not in isolation.

8. Do not assume that an interested customer has selected
   a particular vehicle.

Return ONLY valid JSON in this structure:

{
    "intent": "one_allowed_intent",
    "intent_confidence": 0.0,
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
    "reason": "Short explanation"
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


MODEL_NAMES = [
    "BU Dodo",
    "BU Star",
    "BU Shine",
    "Phoenix",
    "URON",
]


COLOURS = get_all_colours()


# ==================================================
# REGEX PATTERNS
# ==================================================

PRICING_PATTERNS = [
    r"\bprice\b",
    r"\bcost\b",
    r"\bhow much\b",
    r"\bpricing\b",
    r"\bselling price\b",
    r"\bshowroom price\b",
    r"\bon road price\b",
    r"\bquotation\b",
    r"\bdiscount\b",
    r"\boffer price\b",
    r"\bemi amount\b",
    r"\bmonthly emi\b",
    r"\bwhat is the rate\b",
    r"\bhow much does it cost\b",
]

PRODUCT_BUDGET_PATTERNS = [
    r"\bavailable\s+(?:for|under|below|within)\b",
    r"\b(?:under|below|less than)\s*(?:₹|rs\.?\s*)?\d",
    r"\bfit\s+(?:within\s+)?my\s+budget\b",
    r"\bwithin\s+my\s+budget\b",
    r"\bcheapest\b",
    r"\blowest\s+(?:price|cost|rate)\b",
    r"\baffordable\s+(?:model|scooter|vehicle)\b",
]

TEST_RIDE_PATTERNS = [
    r"\btest\s*ride\b",
    r"\bbook\s+(?:a\s+)?(?:test\s*ride|ride)\b",
    r"\barrange\s+(?:a\s+)?test\s*ride\b",
    r"\bschedule\s+(?:a\s+)?test\s*ride\b",
    r"\btry\s+(?:the\s+)?(?:scooter|vehicle|model)\b",
]

HANDOFF_PATTERNS = [
    r"\bhuman\b",
    r"\breal person\b",
    r"\blive agent\b",
    r"\bcustomer support\b",
    r"\btalk to someone\b",
    r"\bcall me\b",
    r"\bcontact your team\b",
    r"\bspeak to an agent\b",
    r"\bconnect me to",
    r"\bshowroom manager\b",
    r"\bsales manager\b",
    r"\bsales executive\b",
    r"\bsales representative\b",
    r"\bsales agent\b",
    r"\bshowroom staff\b",
    r"\btalk to (?:your )?(?:sales|showroom) team\b",
    r"\bspeak to (?:your )?(?:sales|showroom) team\b",
    r"\bconnect me with (?:a )?(?:person|representative|executive)\b",
]

PURCHASE_PATTERNS = [
    r"\bi want to buy\b",
    r"\bi want to purchase\b",
    r"\bready to buy\b",
    r"\bplanning to buy\b",
    r"\blooking to buy\b",
    r"\binterested in buying\b",
    r"\bwant to get an electric\b",
    r"\bi wish to buy\b",
    r"\bi would like to buy\b",
    r"\bwant to purchase\b",
]

BUDGET_PATTERNS = [
    r"\bmy budget\b",
    r"\bbudget is\b",
    r"\bbudget around\b",
    r"\bwithin my budget\b",
    r"\bi can spend\b",
    r"\bi can afford\b",
    r"\bmaximum budget\b",
    r"\bminimum budget\b",
    r"\bup to \d",
]

MODEL_LIST_PATTERNS = [
    r"\bwhat models\b",
    r"\bwhich models\b",
    r"\ball models\b",
    r"\bavailable models\b",
    r"\bshow me (?:all )?(?:the )?(?:available )?(?:bu4 )?(?:electric )?(?:scooter )?models\b",
    r"\bshow (?:me )?all\b",
    r"\bwhat (?:products|vehicles|scooters|bikes) do you have\b",
    r"\bwhich (?:products|vehicles|scooters|bikes) do you have\b",
    r"\bwhich (?:electric )?(?:scooters|vehicles|bikes) do you have\b",
    r"\blist (?:the )?(?:available )?(?:models|products)\b",
    r"\bhow many models\b",
    r"\bmodel list\b",
    r"\bshow me.*(?:models|scooters|vehicles)\b",
    r"\bavailable bu4\b",
]

GREETING_PATTERNS = [
    r"^hi$",
    r"^hello$",
    r"^hey$",
    r"^good morning$",
    r"^good afternoon$",
    r"^good evening$",
]

DISTANCE_PATTERNS = [
    r"\b(\d+(?:\.\d+)?)\s*(?:km|kilometers|kilometres)\s*(?:every day|daily|per day)\b",
    r"\b(?:daily|every day|per day)\s*(?:travel|commute|ride)?\s*(\d+(?:\.\d+)?)\s*(?:km|kilometers|kilometres)\b",
    r"\bi travel around (\d+(?:\.\d+)?)\s*(?:km|kilometers|kilometres)\b",
]


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def matches_any(text: str, patterns: list[str]) -> bool:
    text = text.lower().strip()

    return any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in patterns
    )


def extract_model(text: str) -> str | None:

    for model in MODEL_NAMES:

        if re.search(
            rf"\b{re.escape(model)}\b",
            text,
            re.IGNORECASE,
        ):
            return model

    return None


def extract_colour(text: str) -> str | None:

    for colour in COLOURS:

        if re.search(
            rf"\b{re.escape(colour)}\b",
            text,
            re.IGNORECASE,
        ):
            return colour

    return None


def parse_amount(value: str) -> int | None:

    if not value:
        return None

    cleaned = value.lower().replace(",", "").strip()

    match = re.search(
        r"(\d+(?:\.\d+)?)\s*(lakh|lac|k)?",
        cleaned,
    )

    if not match:
        return None

    amount = float(match.group(1))
    unit = match.group(2)

    if unit in ("lakh", "lac"):
        amount *= 100000

    elif unit == "k":
        amount *= 1000

    return int(amount)


def extract_budget(text: str) -> dict[str, int | None]:

    numbers = re.findall(
        r"\d+(?:,\d{3})*(?:\.\d+)?\s*(?:lakh|lac|k)?",
        text.lower(),
    )

    amounts = []

    for number in numbers:

        amount = parse_amount(number)

        if amount is not None:
            amounts.append(amount)

    if not amounts:
        return {
            "budget_min": None,
            "budget_max": None,
        }

    if len(amounts) >= 2:

        return {
            "budget_min": min(amounts),
            "budget_max": max(amounts),
        }

    return {
        "budget_min": None,
        "budget_max": amounts[0],
    }


def extract_distance(text: str) -> float | None:

    for pattern in DISTANCE_PATTERNS:

        match = re.search(
            pattern,
            text.lower(),
            re.IGNORECASE,
        )

        if match:
            return float(match.group(1))

    return None


def is_contextual_affirmative(
    state: AgentState,
    text: str,
) -> bool:

    normalized_text = re.sub(
        r"[^\w\s]",
        "",
        text.lower()
    ).strip()

    affirmative_phrases = {
        "yes",
        "yes please",
        "yes i am interested",
        "yes im interested",
        "sure",
        "of course",
        "definitely",
        "i am interested",
        "im interested",
    }

    if normalized_text not in affirmative_phrases:
        return False

    history = state.get("conversation_history", [])

    last_assistant_message = next(
        (
            item.get("content", "")
            for item in reversed(history)
            if item.get("role") == "assistant"
        ),
        "",
    )

    previous_text = last_assistant_message.lower()

    contextual_questions = [
        "would you like to know more",
        "would you like to explore",
        "interested in any of these models",
        "which model would you like to know",
    ]

    return any(
        phrase in previous_text
        for phrase in contextual_questions
    )


# ==================================================
# DETERMINISTIC DETECTION
# ==================================================

def deterministic_detection(
    state: AgentState,
    message: str,
) -> dict[str, Any] | None:

    text = message.lower().strip()

    existing_data = dict(
        state.get("extracted_data", {})
    )

    model = extract_model(message)
    colour = extract_colour(message)
    distance = extract_distance(message)

    # Preserve explicitly mentioned model preference.
    if model:
        existing_data["preferred_model"] = model

    # Validate an existing colour when the customer selects a model.
    selected_model = existing_data.get("preferred_model")
    existing_colour = existing_data.get("preferred_colour")

    if (
        selected_model
        and existing_colour
        and not is_colour_available_for_model(
            selected_model,
            existing_colour
        )
    ):
        existing_data["preferred_colour"] = None

    # Save a new colour only when it is valid for the selected model.
    if colour:
        if selected_model:
            if is_colour_available_for_model(selected_model, colour):
                existing_data["preferred_colour"] = colour
        else:
            # No model selected yet; retain the catalogue colour preference.
            existing_data["preferred_colour"] = colour

    if distance is not None:
        existing_data["daily_distance_km"] = distance

    if distance is not None:
        existing_data["daily_distance_km"] = distance

    # ----------------------------------------------
    # PRODUCT-SPECIFIC BUDGET / PRICING
    # ----------------------------------------------

    product_budget_question = (
        model is not None
        and (
            re.search(
                r"\b(?:under|below|within|less than|cheaper than)\s*[^0-9a-z]{0,3}\s*\d",
                text,
                re.IGNORECASE,
            )
            or re.search(
                r"\b(?:fit|come|fall)\s+(?:within\s+)?my budget\b",
                text,
                re.IGNORECASE,
            )
            or re.search(
                r"\b(?:affordable|budget[- ]friendly)\b",
                text,
                re.IGNORECASE,
            )
        )
    )

    # ----------------------------------------------
    # PRICING
    # ----------------------------------------------

    if (
        product_budget_question
        or matches_any(text, PRICING_PATTERNS)
    ):
        return {
            "intent": "pricing_inquiry",
            "intent_confidence": 0.99,
            "sentiment": "neutral",
            "extracted_data": existing_data,
            "should_handoff": False,
            "detection_method": "deterministic",
            "deterministic_response": PRICE_RESPONSE,
            "reason": "Customer asked about product pricing.",
        }

    # ----------------------------------------------
    # HUMAN HANDOFF
    # ----------------------------------------------

    if matches_any(text, HANDOFF_PATTERNS):
        return {
            "intent": "human_handoff",
            "intent_confidence": 0.99,
            "sentiment": "neutral",
            "extracted_data": existing_data,
            "should_handoff": True,
            "detection_method": "deterministic",
            "deterministic_response": HANDOFF_RESPONSE,
            "reason": "Customer requested human assistance.",
        }

    # ----------------------------------------------
    # TEST RIDE
    # ----------------------------------------------

    if matches_any(text, TEST_RIDE_PATTERNS):

        existing_data["test_ride_interest"] = True

        return {
            "intent": "test_ride",
            "intent_confidence": 0.99,
            "sentiment": "positive",
            "extracted_data": existing_data,
            "should_handoff": False,
            "detection_method": "deterministic",
            "deterministic_response": TEST_RIDE_RESPONSE,
            "reason": "Customer requested a test ride.",
        }

    # ----------------------------------------------
    # PURCHASE INTENT
    # ----------------------------------------------

    if matches_any(text, PURCHASE_PATTERNS):
        return {
            "intent": "purchase_intent",
            "intent_confidence": 0.98,
            "sentiment": "positive",
            "extracted_data": existing_data,
            "should_handoff": False,
            "detection_method": "deterministic",
            "deterministic_response": PURCHASE_RESPONSE,
            "reason": "Customer explicitly expressed purchase intent.",
        }

    # ----------------------------------------------
    # MODEL LISTING
    # ----------------------------------------------

    if matches_any(text, MODEL_LIST_PATTERNS):
        return {
            "intent": "product_inquiry",
            "intent_confidence": 0.98,
            "sentiment": "positive",
            "extracted_data": existing_data,
            "should_handoff": False,
            "detection_method": "deterministic",
            "deterministic_response": build_model_list_response(),
            "reason": "Customer requested the BU4 model list.",
        }

    # ----------------------------------------------
    # BUDGET
    # ----------------------------------------------

    if matches_any(text, BUDGET_PATTERNS):

        budget = extract_budget(message)

        existing_data.update({
            key: value
            for key, value in budget.items()
            if value is not None
        })

        if model:
            response = (
                f"Thank you for sharing your budget and interest "
                f"in {model}. Our showroom team can assist you "
                "with further details. Would you like to arrange "
                "a test ride?"
            )
        else:
            response = (
                "Thank you for sharing your budget. "
                "Which BU4 model are you interested in?"
            )

        return {
            "intent": "usage_requirement",
            "intent_confidence": 0.96,
            "sentiment": "positive",
            "extracted_data": existing_data,
            "should_handoff": False,
            "detection_method": "deterministic",
            "deterministic_response": response,
            "reason": "Customer shared a budget requirement.",
        }

    # ----------------------------------------------
    # DAILY TRAVEL DISTANCE
    # ----------------------------------------------

    if distance is not None:

        if model:
            response = (
                f"Thank you for sharing your daily travel "
                f"requirement and interest in {model}. "
                "Would you like to arrange a test ride?"
            )
        else:
            response = (
                "Thank you for sharing your daily travel "
                "requirement. Which BU4 model are you interested in?"
            )

        return {
            "intent": "usage_requirement",
            "intent_confidence": 0.96,
            "sentiment": "positive",
            "extracted_data": existing_data,
            "should_handoff": False,
            "detection_method": "deterministic",
            "deterministic_response": response,
            "reason": "Customer shared daily travel distance.",
        }

    # ----------------------------------------------
    # GREETING
    # ----------------------------------------------

    if matches_any(text, GREETING_PATTERNS):
        return {
            "intent": "greeting",
            "intent_confidence": 0.99,
            "sentiment": "positive",
            "extracted_data": existing_data,
            "should_handoff": False,
            "detection_method": "deterministic",
            "deterministic_response": GREETING_RESPONSE,
            "reason": "Customer sent a greeting.",
        }

    # ----------------------------------------------
    # MODEL OR COLOUR MENTION
    # ----------------------------------------------

    if model or colour:
        return {
            "intent": "product_inquiry",
            "intent_confidence": 0.95,
            "sentiment": "positive",
            "extracted_data": existing_data,
            "should_handoff": False,
            "detection_method": "deterministic",
            "deterministic_response": (
                f"Thank you for your interest in "
                f"{model or 'our BU4 vehicle'}. "
                "Our showroom team can assist you with further details. "
                "Would you like to arrange a test ride?"
            ),
            "reason": "Customer mentioned a specific model or colour.",
        }

    # ----------------------------------------------
    # CONTEXTUAL AFFIRMATIVE
    # ----------------------------------------------

    if is_contextual_affirmative(state, text):
        return {
            "intent": "product_inquiry",
            "intent_confidence": 0.95,
            "sentiment": "positive",
            "extracted_data": existing_data,
            "should_handoff": False,
            "detection_method": "deterministic",
            "deterministic_response": CONTEXTUAL_INTEREST_RESPONSE,
            "reason": (
                "Customer expressed interest in response "
                "to the previous model question."
            ),
        }

    return None


# ==================================================
# LLM FALLBACK
# ==================================================

async def intent_detection_node(
    state: AgentState,
) -> dict[str, Any]:

    message = state.get("customer_message", "")

    # First try deterministic detection.
    deterministic_result = deterministic_detection(
        state,
        message,
    )

    if deterministic_result:

        print("\n========== DETERMINISTIC INTENT DETECTION ==========")
        print("INTENT:", deterministic_result["intent"])
        print("METHOD:", deterministic_result["detection_method"])

        return deterministic_result

    # If no API key is available, use safe fallback.
    if not groq_client:

        print("Groq API key missing. Using fallback.")

        return {
            "intent": "other",
            "intent_confidence": 0.0,
            "sentiment": "neutral",
            "extracted_data": state.get("extracted_data", {}),
            "should_handoff": False,
            "detection_method": "fallback",
            "deterministic_response": (
                "Thank you for contacting ATOZ Auto Hub. "
                "Our team will be happy to assist you."
            ),
            "reason": "Groq API key unavailable.",
        }

    # Prepare recent conversation history.
    history = state.get("conversation_history", [])

    recent_history = history[-10:]

    history_text = "\n".join(
        f"{item.get('role', 'unknown')}: {item.get('content', '')}"
        for item in recent_history
    )

    user_prompt = f"""
Conversation history:

{history_text}

Latest customer message:

{message}

Detect the intent and extract customer information.

Return only valid JSON.
"""

    try:

        completion = await groq_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": INTENT_PROMPT,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
            temperature=0.1,
            max_tokens=700,
            response_format={
                "type": "json_object"
            },
        )

        content = completion.choices[0].message.content

        result = json.loads(content)

        detected_intent = result.get("intent", "other")

        if detected_intent not in ALLOWED_INTENTS:
            detected_intent = "other"

        confidence = result.get("intent_confidence", 0.0)

        try:
            confidence = float(confidence)
        except (TypeError, ValueError):
            confidence = 0.0

        confidence = max(0.0, min(confidence, 1.0))

        extracted_data = dict(
            state.get("extracted_data", {})
        )

        llm_extracted_data = result.get(
            "extracted_data",
            {},
        )

        if isinstance(llm_extracted_data, dict):

            extracted_data.update({
                key: value
                for key, value in llm_extracted_data.items()
                if value is not None and value != ""
            })

        print("\n========== LLM INTENT DETECTION ==========")
        print("MODEL:", GROQ_MODEL)
        print("INTENT:", detected_intent)
        print("CONFIDENCE:", confidence)

        return {
            "intent": detected_intent,
            "intent_confidence": confidence,
            "sentiment": result.get("sentiment", "neutral"),
            "extracted_data": extracted_data,
            "should_handoff": bool(
                result.get("should_handoff", False)
            ),
            "detection_method": "llm",
            "reason": result.get("reason", ""),
        }

    except Exception as error:

        print("\n========== INTENT DETECTION ERROR ==========")
        print("ERROR:", str(error))

        return {
            "intent": "other",
            "intent_confidence": 0.0,
            "sentiment": "neutral",
            "extracted_data": state.get("extracted_data", {}),
            "should_handoff": False,
            "detection_method": "fallback",
            "deterministic_response": (
                "Thank you for contacting ATOZ Auto Hub. "
                "Our team will be happy to assist you. "
                "Could you please share a little more information?"
            ),
            "reason": "LLM intent detection failed.",
            "errors": [str(error)],
        }
