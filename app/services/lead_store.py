
from datetime import datetime, timezone
import re

from app.services.database import supabase


LEAD_FIELDS = {
    "preferred_model",
    "preferred_colour",
    "intended_usage",
    "daily_distance_km",
    "desired_range_km",
    "budget_min",
    "budget_max",
    "location",
    "purchase_timeline",
    "test_ride_interest",
}


# --------------------------------------------------
# CLEAN EXTRACTED DATA
# --------------------------------------------------

def clean_lead_data(extracted_data: dict) -> dict:
    """
    Accept only approved lead fields.
    Ignore missing, None and empty strings.
    Preserve valid False and numeric zero values.
    """

    if not isinstance(extracted_data, dict):
        return {}

    cleaned_data = {}

    for field in LEAD_FIELDS:
        value = extracted_data.get(field)

        if value is None:
            continue

        if isinstance(value, str):
            value = value.strip()

            if not value:
                continue

        if field == "test_ride_interest":
            if isinstance(value, str):
                normalized = value.lower()

                if normalized in {"true", "yes", "interested"}:
                    value = True
                elif normalized in {"false", "no", "not interested"}:
                    value = False
                else:
                    continue

            elif not isinstance(value, bool):
                continue

        cleaned_data[field] = value

    return cleaned_data


# --------------------------------------------------
# PURCHASE TIMELINE SCORING
# --------------------------------------------------

def get_purchase_timeline_score(timeline) -> int:
    """
    Calculate score from explicitly stated purchase timeline.
    """

    if not isinstance(timeline, str):
        return 0

    text = timeline.lower().strip()

    if any(term in text for term in (
        "immediately",
        "asap",
        "right now",
        "this week",
        "within a week",
        "within one week",
    )):
        return 25

    if any(term in text for term in (
        "this month",
        "within a month",
        "within one month",
    )):
        return 15

    match = re.search(
        r"(\d+(?:\.\d+)?)\s*(days?|weeks?|months?)",
        text
    )

    if not match:
        return 0

    amount = float(match.group(1))
    unit = match.group(2)

    if unit.startswith("day"):
        days = amount
    elif unit.startswith("week"):
        days = amount * 7
    else:
        days = amount * 30

    if days <= 7:
        return 25

    if days <= 30:
        return 15

    return 0


# --------------------------------------------------
# LEAD SCORE CALCULATION
# --------------------------------------------------

def calculate_lead_score(lead_data: dict) -> dict:
    """
    Calculate a rule-based lead score.

    Maximum score is capped at 100.
    """

    score = 0

    # Purchase intent
    if lead_data.get("purchase_intent") is True:
        score += 30

    # Test ride interest
    if lead_data.get("test_ride_interest") is True:
        score += 25

    # Purchase timeline
    score += get_purchase_timeline_score(
        lead_data.get("purchase_timeline")
    )

    # Preferred model
    if lead_data.get("preferred_model"):
        score += 10

    # Budget information
    if (
        lead_data.get("budget_min") is not None
        or lead_data.get("budget_max") is not None
    ):
        score += 10

    # Daily usage information
    if lead_data.get("daily_distance_km") is not None:
        score += 10

    # Location
    if lead_data.get("location"):
        score += 5

    score = min(score, 100)

    if score >= 70:
        temperature = "hot"
    elif score >= 35:
        temperature = "warm"
    else:
        temperature = "cold"

    return {
        "lead_score": score,
        "lead_temperature": temperature,
    }


# --------------------------------------------------
# UPSERT LEAD
# --------------------------------------------------

def upsert_lead(
    customer_id: str,
    conversation_id: str,
    extracted_data: dict,
    intent: str | None = None,
) -> dict:
    """
    Create or update one lead per conversation.

    New non-empty information is merged with existing data.
    Missing information never overwrites existing values.
    Purchase intent remains True once detected.
    Score and temperature are recalculated from merged data.
    """

    new_data = clean_lead_data(extracted_data)

    new_purchase_intent = intent == "purchase_intent"

    if not new_data and not new_purchase_intent:
        return {
            "status": "skipped",
            "reason": "No new lead information available."
        }

    try:
        existing_result = (
            supabase.table("leads")
            .select("*")
            .eq("conversation_id", conversation_id)
            .limit(1)
            .execute()
        )

        now = datetime.now(timezone.utc).isoformat()

        # ------------------------------------------
        # UPDATE EXISTING LEAD
        # ------------------------------------------

        if existing_result.data:

            existing_lead = existing_result.data[0]

            merged_data = {
                field: existing_lead.get(field)
                for field in LEAD_FIELDS
            }

            merged_data.update(new_data)

            # Purchase intent is retained once detected.
            merged_data["purchase_intent"] = (
                existing_lead.get("purchase_intent", False)
                or new_purchase_intent
            )

            score_data = calculate_lead_score({
                **merged_data,
                "purchase_intent": merged_data["purchase_intent"],
            })

            update_data = {
                **new_data,
                **score_data,
                "purchase_intent": merged_data["purchase_intent"],
            }

            # Only write fields whose values actually changed.
            update_data = {
                field: value
                for field, value in update_data.items()
                if existing_lead.get(field) != value
            }

            if not update_data:
                return {
                    "status": "unchanged",
                    "lead": existing_lead,
                }

            update_data["updated_at"] = now

            result = (
                supabase.table("leads")
                .update(update_data)
                .eq("id", existing_lead["id"])
                .execute()
            )

            return {
                "status": "updated",
                "lead": result.data[0] if result.data else None,
            }

        # ------------------------------------------
        # CREATE NEW LEAD
        # ------------------------------------------

        lead_data = {
            "customer_id": customer_id,
            "conversation_id": conversation_id,
            **new_data,
            "purchase_intent": new_purchase_intent,
            "lead_status": "new",
        }

        score_data = calculate_lead_score(lead_data)

        lead_data.update(score_data)

        result = (
            supabase.table("leads")
            .insert(lead_data)
            .execute()
        )

        return {
            "status": "created",
            "lead": result.data[0] if result.data else None,
        }

    except Exception as error:
        print("Lead persistence failed:", str(error))
        raise
