
from app.services.lead_store import (
    calculate_lead_score,
    get_purchase_timeline_score,
)


def run_tests():

    print("\n========== LEAD SCORING TEST ==========")

    # Test 1: Basic lead
    result = calculate_lead_score({
        "preferred_model": "BU Star",
        "daily_distance_km": 35,
    })

    assert result["lead_score"] == 20
    assert result["lead_temperature"] == "cold"

    print("PASS: Basic lead scoring")

    # Test 2: Warm lead
    result = calculate_lead_score({
        "preferred_model": "BU Star",
        "test_ride_interest": True,
    })

    assert result["lead_score"] == 35
    assert result["lead_temperature"] == "warm"

    print("PASS: Warm lead classification")

    # Test 3: Hot lead
    result = calculate_lead_score({
        "purchase_intent": True,
        "test_ride_interest": True,
        "purchase_timeline": "within 7 days",
        "preferred_model": "BU Star",
    })

    assert result["lead_score"] == 90
    assert result["lead_temperature"] == "hot"

    print("PASS: Hot lead classification")

    # Test 4: Maximum score cap
    result = calculate_lead_score({
        "purchase_intent": True,
        "test_ride_interest": True,
        "purchase_timeline": "within 7 days",
        "preferred_model": "BU Star",
        "budget_min": 50000,
        "daily_distance_km": 35,
        "location": "Kolkata",
    })

    assert result["lead_score"] == 100

    print("PASS: Maximum score capped at 100")

    # Test 5: Purchase timeline
    assert get_purchase_timeline_score("within 7 days") == 25
    assert get_purchase_timeline_score("within 30 days") == 15
    assert get_purchase_timeline_score("within 3 months") == 0

    print("PASS: Purchase timeline scoring")

    # Test 6: Missing information
    result = calculate_lead_score({})

    assert result["lead_score"] == 0
    assert result["lead_temperature"] == "cold"

    print("PASS: Empty lead classification")

    print("\nALL LEAD SCORING TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
