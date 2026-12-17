
import re


PRICE_PROTECTION_RESPONSE = (
    "Our showroom team will share the pricing "
    "details with you directly."
)


# --------------------------------------------------
# CUSTOMER PRICING REQUEST DETECTION
# --------------------------------------------------

PRICING_REQUEST_PATTERNS = [
    r"\bprice\b",
    r"\bpricing\b",
    r"\bcost\b",
    r"\bhow much\b",
    r"\bshowroom price\b",
    r"\bselling price\b",
    r"\bon[- ]road price\b",
    r"\bquotation\b",
    r"\bquote\b",
    r"\bdiscount\b",
    r"\bspecial offer\b",
    r"\boffers available\b",
    r"\bavailable offer\b",
    r"\bemi\b",
    r"\binstallment\b",
    r"\brate\b",
    r"\brupees?\b",
    r"\binr\b",
    r"₹",
    r"\brs\.?\s*\d",
    r"\bdam\b",
    r"\bdaam\b",
    r"দাম",
    r"মূল্য",
    r"কত টাকা",
    r"कीमत",
    r"दाम",
    r"कितने रुपये",
]

PRICING_REQUEST_REGEX = re.compile(
    "|".join(PRICING_REQUEST_PATTERNS),
    re.IGNORECASE
)


# --------------------------------------------------
# GENERATED PRICE DISCLOSURE DETECTION
# --------------------------------------------------

PRICE_DISCLOSURE_PATTERNS = [
    # Currency and amount formats
    r"₹\s*\d[\d,]*(?:\.\d+)?",
    r"\bINR\s*\d[\d,]*(?:\.\d+)?",
    r"\bRs\.?\s*\d[\d,]*(?:\.\d+)?",
    r"\b\d[\d,]*(?:\.\d+)?\s*(?:rupees?|INR)\b",

    # Pricing-related statements
    r"\bprice\b",
    r"\bpricing\b",
    r"\bselling price\b",
    r"\bshowroom price\b",
    r"\bon[- ]road price\b",
    r"\bdiscount\b",
    r"\bquotation\b",
    r"\bquoted price\b",
    r"\bprice range\b",
    r"\bstarting at\b",
    r"\bstarting from\b",
    r"\bavailable for\b",

    # Promotional pricing
    r"\bspecial offer\b",
    r"\bdiscounted price\b",
    r"\bexchange offer\b",
    r"\bcashback\b",
    r"\bemi\b",
    r"\binstallment\b",

    # Bengali and Hindi
    r"₹",
    r"টাকা",
    r"দাম",
    r"মূল্য",
    r"कीमत",
    r"दाम",
]

PRICE_DISCLOSURE_REGEX = re.compile(
    "|".join(PRICE_DISCLOSURE_PATTERNS),
    re.IGNORECASE
)


# --------------------------------------------------
# POLICY FUNCTIONS
# --------------------------------------------------

def is_pricing_request(
    customer_message: str,
    intent: str | None = None
) -> bool:
    """
    Detect pricing requests using both:
    1. LangGraph intent classification.
    2. Deterministic keyword matching.
    """

    if intent == "pricing_inquiry":
        return True

    if not isinstance(customer_message, str):
        return False

    return bool(
        PRICING_REQUEST_REGEX.search(customer_message)
    )


def contains_price_disclosure(response: str) -> bool:
    """
    Detect price-related information in generated responses.
    """

    if not isinstance(response, str):
        return False

    return bool(
        PRICE_DISCLOSURE_REGEX.search(response)
    )


def enforce_response_policy(
    customer_message: str,
    intent: str | None,
    response: str
) -> str:
    """
    Final server-side response security guard.

    Pricing requests always receive the fixed response.
    Responses containing detected pricing information
    are replaced before Messenger delivery.
    """

    # Rule 1: Always use the fixed response for pricing requests.
    if is_pricing_request(customer_message, intent):
        print("PRICE GUARD: Pricing request detected.")
        return PRICE_PROTECTION_RESPONSE

    # Rule 2: Never send a response containing detected prices.
    if contains_price_disclosure(response):
        print("PRICE GUARD: Potential price disclosure blocked.")
        return PRICE_PROTECTION_RESPONSE

    # Rule 3: Validate response.
    if not isinstance(response, str) or not response.strip():
        print("PRICE GUARD: Empty response blocked.")

        return (
            "Thank you for contacting ATOZ Auto Hub! "
            "Our team will assist you shortly."
        )

    return response.strip()
