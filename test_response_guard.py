
from app.services.response_guard import (
    PRICE_PROTECTION_RESPONSE,
    is_pricing_request,
    contains_price_disclosure,
    enforce_response_policy,
)


def run_tests():

    print("\n========== RESPONSE SECURITY TEST ==========")

    # Test 1: English pricing request
    assert is_pricing_request(
        "What is the price of BU Star?"
    )

    print("PASS: English pricing request")

    # Test 2: Bengali pricing request
    assert is_pricing_request(
        "BU Star-এর দাম কত?"
    )

    print("PASS: Bengali pricing request")

    # Test 3: Hindi pricing request
    assert is_pricing_request(
        "BU Star की कीमत कितनी है?"
    )

    print("PASS: Hindi pricing request")

    # Test 4: Intent-based pricing detection
    assert is_pricing_request(
        "Tell me about BU Star",
        intent="pricing_inquiry"
    )

    print("PASS: Intent-based pricing detection")

    # Test 5: Currency disclosure detection
    assert contains_price_disclosure(
        "BU Star is available for ₹75,000."
    )

    print("PASS: Currency disclosure detection")

    # Test 6: Discount disclosure detection
    assert contains_price_disclosure(
        "We have a special discount available."
    )

    print("PASS: Discount disclosure detection")

    # Test 7: Pricing request always receives fixed response
    result = enforce_response_policy(
        customer_message="How much does BU Star cost?",
        intent="pricing_inquiry",
        response="BU Star costs ₹75,000."
    )

    assert result == PRICE_PROTECTION_RESPONSE

    print("PASS: Pricing response replaced")

    # Test 8: Price leakage blocked
    result = enforce_response_policy(
        customer_message="Tell me about BU Star",
        intent="product_inquiry",
        response="BU Star is available for ₹75,000."
    )

    assert result == PRICE_PROTECTION_RESPONSE

    print("PASS: Generated price disclosure blocked")

    # Test 9: Safe product response allowed
    safe_response = (
        "BU Star is available in several colours. "
        "Which colour do you prefer?"
    )

    result = enforce_response_policy(
        customer_message="Tell me about BU Star",
        intent="product_inquiry",
        response=safe_response
    )

    assert result == safe_response

    print("PASS: Safe product response allowed")

    # Test 10: Daily distance should remain allowed
    safe_response = "How far do you travel daily? 35 km?"

    result = enforce_response_policy(
        customer_message="I travel 35 km daily.",
        intent="usage_requirement",
        response=safe_response
    )

    assert result == safe_response

    print("PASS: Non-price numerical information allowed")

    print("\nALL RESPONSE SECURITY TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
