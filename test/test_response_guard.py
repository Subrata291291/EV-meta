
from app.services.response_guard import (
    PRICE_PROTECTION_RESPONSE,
    is_pricing_request,
    contains_price_disclosure,
    enforce_response_policy,
)


def test_english_pricing_request():
    assert is_pricing_request(
        "What is the price of BU Star?"
    )


def test_bengali_pricing_request():
    assert is_pricing_request(
        "BU Star-এর দাম কত?"
    )


def test_hindi_pricing_request():
    assert is_pricing_request(
        "BU Star की कीमत कितनी है?"
    )


def test_intent_based_pricing_detection():
    assert is_pricing_request(
        "Tell me about BU Star",
        intent="pricing_inquiry"
    )


def test_currency_disclosure_detection():
    assert contains_price_disclosure(
        "BU Star is available for ₹75,000."
    )


def test_discount_disclosure_detection():
    assert contains_price_disclosure(
        "We have a special discount available."
    )


def test_pricing_request_receives_fixed_response():
    result = enforce_response_policy(
        customer_message="How much does BU Star cost?",
        intent="pricing_inquiry",
        response="BU Star costs ₹75,000."
    )

    assert result == PRICE_PROTECTION_RESPONSE


def test_generated_price_disclosure_blocked():
    result = enforce_response_policy(
        customer_message="Tell me about BU Star",
        intent="product_inquiry",
        response="BU Star is available for ₹75,000."
    )

    assert result == PRICE_PROTECTION_RESPONSE


def test_safe_product_response_allowed():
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


def test_non_price_numerical_information_allowed():
    safe_response = "How far do you travel daily? 35 km?"

    result = enforce_response_policy(
        customer_message="I travel 35 km daily.",
        intent="usage_requirement",
        response=safe_response
    )

    assert result == safe_response
