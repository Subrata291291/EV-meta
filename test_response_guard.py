from app.services.response_guard import (
    enforce_response_policy,
    BUDGET_ACKNOWLEDGEMENT,
    PRICE_PROTECTION_RESPONSE,
)

# Budget should not trigger price protection.
result = enforce_response_policy(
    customer_message="My budget is around 80000 to 100000.",
    intent="purchase_intent",
    response="Your budget is ₹80,000 to ₹1,00,000."
)

assert result == BUDGET_ACKNOWLEDGEMENT
print("PASS: Budget statement handled separately")


# Product discovery should not trigger price protection.
result = enforce_response_policy(
    customer_message="Show me all available BU4 scooter models.",
    intent="product_inquiry",
    response="Here are the BU4 models available for you."
)

assert result == "Here are the BU4 models available for you."
print("PASS: Product discovery allowed")


# Explicit pricing request must remain protected.
result = enforce_response_policy(
    customer_message="What is the price of BU Star?",
    intent="pricing_inquiry",
    response="BU Star costs ₹75,000."
)

assert result == PRICE_PROTECTION_RESPONSE
print("PASS: Explicit pricing request protected")


# Product price disclosure must remain blocked.
result = enforce_response_policy(
    customer_message="Tell me more about BU Star.",
    intent="product_inquiry",
    response="BU Star costs ₹75,000."
)

assert result == PRICE_PROTECTION_RESPONSE
print("PASS: Generated product price blocked")


# Budget + explicit pricing request.
result = enforce_response_policy(
    customer_message="My budget is 80000. What is the price?",
    intent="purchase_intent",
    response="BU Star costs ₹75,000."
)

assert result == PRICE_PROTECTION_RESPONSE
print("PASS: Explicit pricing request overrides budget")

# Budget comparison must be blocked.
result = enforce_response_policy(
    customer_message="Tell me about BU Star",
    intent="product_inquiry",
    response="BU Star is within your budget."
)

assert result == (
    "Our showroom team can confirm that detail for you."
)
print("PASS: Budget comparison blocked")


# Unverified battery specifications must be blocked.
result = enforce_response_policy(
    customer_message="Tell me about BU Star",
    intent="product_inquiry",
    response="BU Star has a 3 kWh battery."
)

assert result == (
    "Our showroom team can confirm that detail for you."
)
print("PASS: Unverified battery specification blocked")


# Unverified riding range must be blocked.
result = enforce_response_policy(
    customer_message="Tell me about Phoenix",
    intent="product_inquiry",
    response="Phoenix offers a 100 km riding range."
)

assert result == (
    "Our showroom team can confirm that detail for you."
)
print("PASS: Unverified riding range blocked")


# Safe product information should remain unchanged.
safe_response = "BU Star is a Low Speed Electric Scooter."

result = enforce_response_policy(
    customer_message="Tell me about BU Star",
    intent="product_inquiry",
    response=safe_response
)

assert result == safe_response
print("PASS: Safe catalogue information preserved")