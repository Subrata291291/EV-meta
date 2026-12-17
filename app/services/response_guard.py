
import re


PRICE_PROTECTION_RESPONSE = (
    "Our showroom team will share the pricing "
    "details with you directly."
)

BUDGET_ACKNOWLEDGEMENT = (
    "Thank you for sharing your approximate budget. "
    "I'll note that for our showroom team."
)


# --------------------------------------------------
# EXPLICIT PRICING REQUEST DETECTION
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
# CUSTOMER BUDGET DETECTION
# --------------------------------------------------

BUDGET_PATTERNS = [
    r"\bbudget\b",
    r"\bmy budget\b",
    r"\bwithin my budget\b",
    r"\bafford\b",
    r"\baffordable for me\b",
    r"\bi can spend\b",
    r"\bi can afford\b",
    r"\bspending limit\b",
    r"\bbudget range\b",
    r"\bmaximum budget\b",
    r"\bmax budget\b",
]

BUDGET_REGEX = re.compile(
    "|".join(BUDGET_PATTERNS),
    re.IGNORECASE
)


def is_budget_statement(customer_message: str) -> bool:

    if not isinstance(customer_message, str):
        return False

    return bool(BUDGET_REGEX.search(customer_message))


# --------------------------------------------------
# GENERATED PRICE DISCLOSURE DETECTION
# --------------------------------------------------

PRICE_DISCLOSURE_PATTERNS = [

    # Currency and amount formats
    r"₹\s*\d[\d,]*(?:\.\d+)?",
    r"\bINR\s*\d[\d,]*(?:\.\d+)?",
    r"\bRs\.?\s*\d[\d,]*(?:\.\d+)?",
    r"\b\d[\d,]*(?:\.\d+)?\s*(?:rupees?|INR)\b",

    # Explicit pricing statements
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

    # Promotional pricing
    r"\bspecial offer\b",
    r"\bdiscounted price\b",
    r"\bexchange offer\b",
    r"\bcashback\b",
    r"\bemi\b",
    r"\binstallment\b",

    # Bengali and Hindi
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

    if not isinstance(customer_message, str):
        return intent == "pricing_inquiry"

    # Explicit pricing language always takes priority.
    if PRICING_REQUEST_REGEX.search(customer_message):
        return True

    # A budget statement alone is not a pricing request.
    if is_budget_statement(customer_message):
        return False

    # Use classifier intent only when the message is
    # not clearly a budget statement.
    return intent == "pricing_inquiry"


def contains_price_disclosure(response: str) -> bool:

    if not isinstance(response, str):
        return False

    return bool(
        PRICE_DISCLOSURE_REGEX.search(response)
    )


# --------------------------------------------------
# FINAL SERVER-SIDE RESPONSE POLICY
# --------------------------------------------------

def enforce_response_policy(
    customer_message: str,
    intent: str | None,
    response: str
) -> str:

    # Rule 1: Explicit product pricing request.
    if is_pricing_request(customer_message, intent):

        print("PRICE GUARD: Pricing request detected.")

        return PRICE_PROTECTION_RESPONSE

    # Rule 2: Budget statement.
    # Do not repeat the customer's budget amount.
    if is_budget_statement(customer_message):

        print("PRICE GUARD: Budget statement acknowledged.")

        return BUDGET_ACKNOWLEDGEMENT

    # Rule 3: Block generated product price disclosures.
    if contains_price_disclosure(response):

        print("PRICE GUARD: Potential price disclosure blocked.")

        return PRICE_PROTECTION_RESPONSE

    # Rule 4: Validate response.
    if not isinstance(response, str) or not response.strip():

        print("PRICE GUARD: Empty response blocked.")

        return (
            "Thank you for contacting ATOZ Auto Hub! "
            "Our team will assist you shortly."
        )

    return response.strip()
