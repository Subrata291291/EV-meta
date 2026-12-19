
from app.services.lead_store import (
    calculate_lead_score,
    get_purchase_timeline_score,
)


def test_basic_lead_scoring():
    result = calculate_lead_score({
        "preferred_model": "BU Star",
        "daily_distance_km": 35,
    })

    assert result["lead_score"] == 20
    assert result["lead_temperature"] == "cold"


def test_warm_lead_classification():
    result = calculate_lead_score({
        "preferred_model": "BU Star",
        "test_ride_interest": True,
    })

    assert result["lead_score"] == 35
    assert result["lead_temperature"] == "warm"


def test_hot_lead_classification():
    result = calculate_lead_score({
        "purchase_intent": True,
        "test_ride_interest": True,
        "purchase_timeline": "within 7 days",
        "preferred_model": "BU Star",
    })

    assert result["lead_score"] == 90
    assert result["lead_temperature"] == "hot"


def test_maximum_lead_score_cap():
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


def test_purchase_timeline_scoring():
    assert get_purchase_timeline_score("within 7 days") == 25
    assert get_purchase_timeline_score("within 30 days") == 15
    assert get_purchase_timeline_score("within 3 months") == 0


def test_empty_lead_classification():
    result = calculate_lead_score({})

    assert result["lead_score"] == 0
    assert result["lead_temperature"] == "cold"
