
import uuid

from app.services.database import supabase
from app.services.conversation_store import (
    get_or_create_customer,
    get_or_create_conversation,
)
from app.services.lead_store import upsert_lead
from app.services.intent_detector import deterministic_detection


def run_lead_update_test():

    page_id = "TEST_LEAD_UPDATE"
    sender_id = f"TEST_{uuid.uuid4()}"

    customer_id = None
    conversation_id = None

    try:
        print("\n========== DETERMINISTIC LEAD UPDATE TEST ==========")

        # 1. Create test customer
        customer = get_or_create_customer(
            page_id=page_id,
            sender_id=sender_id,
        )

        customer_id = customer["id"]
        print("PASS: Customer created")

        # 2. Create test conversation
        conversation = get_or_create_conversation(
            customer_id=customer_id,
            page_id=page_id,
        )

        conversation_id = conversation["id"]
        print("PASS: Conversation created")

        # 3. First message: preferred model
        first_message = "I am interested in BU Star."

        first_detection = deterministic_detection(
            {},
            first_message,
        )

        assert first_detection is not None
        assert first_detection["extracted_data"]["preferred_model"] == "BU Star"
        assert first_detection["detection_method"] == "deterministic"

        first_result = upsert_lead(
            customer_id=customer_id,
            conversation_id=conversation_id,
            extracted_data=first_detection["extracted_data"],
            intent=first_detection["intent"],
        )

        assert first_result["status"] == "created"

        print("PASS: BU Star preference extracted and saved")

        # 4. Second message: budget
        second_message = "My budget is 80000"

        second_detection = deterministic_detection(
            {},
            second_message,
        )

        assert second_detection is not None
        assert second_detection["extracted_data"]["budget_max"] == 80000
        assert second_detection["detection_method"] == "deterministic"

        second_result = upsert_lead(
            customer_id=customer_id,
            conversation_id=conversation_id,
            extracted_data=second_detection["extracted_data"],
            intent=second_detection["intent"],
        )

        assert second_result["status"] == "updated"

        print("PASS: Budget extracted and saved")

        # 5. Third message: daily distance
        third_message = "I travel 60 km every day"

        third_detection = deterministic_detection(
            {},
            third_message,
        )

        assert third_detection is not None
        assert third_detection["extracted_data"]["daily_distance_km"] == 60.0
        assert third_detection["detection_method"] == "deterministic"

        third_result = upsert_lead(
            customer_id=customer_id,
            conversation_id=conversation_id,
            extracted_data=third_detection["extracted_data"],
            intent=third_detection["intent"],
        )

        assert third_result["status"] == "updated"

        print("PASS: Daily distance extracted and saved")

        # 6. Read final lead from Supabase
        lead_result = (
            supabase.table("leads")
            .select("*")
            .eq("conversation_id", conversation_id)
            .execute()
        )

        assert len(lead_result.data) == 1, (
            "Expected exactly one lead"
        )

        lead = lead_result.data[0]

        print("\n========== FINAL SUPABASE LEAD ==========")

        print("Preferred model:", lead.get("preferred_model"))
        print("Budget max:", lead.get("budget_max"))
        print("Daily distance:", lead.get("daily_distance_km"))
        print("Lead score:", lead.get("lead_score"))
        print("Lead temperature:", lead.get("lead_temperature"))

        # 7. Verify all previous data is preserved
        assert lead["preferred_model"] == "BU Star"
        assert float(lead["budget_max"]) == 80000
        assert float(lead["daily_distance_km"]) == 60

        print("\nPASS: Preferred model preserved")
        print("PASS: Budget preserved")
        print("PASS: Daily distance preserved")

        # 8. Verify score
        assert lead["lead_score"] == 30
        assert lead["lead_temperature"] == "cold"

        print("PASS: Lead score is 30")
        print("PASS: Lead temperature is cold")

        # 9. Verify empty values do not overwrite
        empty_result = upsert_lead(
            customer_id=customer_id,
            conversation_id=conversation_id,
            extracted_data={
                "preferred_model": None,
                "budget_max": None,
                "daily_distance_km": None,
            },
        )

        assert empty_result["status"] == "skipped"

        print("PASS: Empty values did not overwrite existing data")

        print("\nALL DETERMINISTIC LEAD UPDATE TESTS PASSED!")

    finally:

        # 10. Cleanup test records
        if conversation_id:

            supabase.table("leads").delete().eq(
                "conversation_id", conversation_id
            ).execute()

            supabase.table("conversations").delete().eq(
                "id", conversation_id
            ).execute()

        if customer_id:

            supabase.table("customers").delete().eq(
                "id", customer_id
            ).execute()

        print("\nTest cleanup completed.")


if __name__ == "__main__":
    run_lead_update_test()
