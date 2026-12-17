
import uuid
from datetime import datetime

from app.services.database import supabase
from app.services.conversation_store import (
    get_or_create_customer,
    get_or_create_conversation,
)
from app.services.lead_store import upsert_lead


def run_test():

    page_id = "TEST_SCORING_DB"
    sender_id = f"TEST_{uuid.uuid4()}"

    customer_id = None
    conversation_id = None

    try:
        print("\n========== LEAD SCORING DATABASE TEST ==========")

        # 1. Create customer
        customer = get_or_create_customer(
            page_id=page_id,
            sender_id=sender_id
        )
        customer_id = customer["id"]

        print("PASS: Customer created")

        # 2. Create conversation
        conversation = get_or_create_conversation(
            customer_id=customer_id,
            page_id=page_id
        )
        conversation_id = conversation["id"]

        print("PASS: Conversation created")

        # 3. Create a hot lead
        first_result = upsert_lead(
            customer_id=customer_id,
            conversation_id=conversation_id,
            extracted_data={
                "preferred_model": "BU Star",
                "test_ride_interest": True,
                "purchase_timeline": "within 7 days",
            },
            intent="purchase_intent",
        )

        assert first_result["status"] == "created"

        print("PASS: Lead created")

        # 4. Verify saved score and temperature
        lead_result = (
            supabase.table("leads")
            .select("*")
            .eq("conversation_id", conversation_id)
            .single()
            .execute()
        )

        lead = lead_result.data

        print("\nInitial saved lead:")
        print("Score:", lead["lead_score"])
        print("Temperature:", lead["lead_temperature"])
        print("Purchase intent:", lead["purchase_intent"])

        assert lead["lead_score"] == 90
        assert lead["lead_temperature"] == "hot"
        assert lead["purchase_intent"] is True

        print("PASS: Hot lead score persisted")

        # 5. Update with new information
        old_updated_at = lead["updated_at"]

        second_result = upsert_lead(
            customer_id=customer_id,
            conversation_id=conversation_id,
            extracted_data={
                "preferred_colour": "Blue",
            },
            intent="general_question",
        )

        assert second_result["status"] == "updated"

        print("PASS: Existing lead updated")

        # 6. Verify merged data and recalculated score
        updated_result = (
            supabase.table("leads")
            .select("*")
            .eq("conversation_id", conversation_id)
            .single()
            .execute()
        )

        updated_lead = updated_result.data

        assert updated_lead["preferred_model"] == "BU Star"
        assert updated_lead["preferred_colour"] == "Blue"
        assert updated_lead["purchase_intent"] is True
        assert updated_lead["lead_score"] == 90
        assert updated_lead["lead_temperature"] == "hot"

        print("PASS: Previous lead information preserved")
        print("PASS: New colour saved")
        print("PASS: Purchase intent preserved")
        print("PASS: Score recalculated correctly")

        # 7. Verify updated_at
        new_updated_at = updated_lead["updated_at"]

        old_time = datetime.fromisoformat(
            old_updated_at.replace("Z", "+00:00")
        )
        new_time = datetime.fromisoformat(
            new_updated_at.replace("Z", "+00:00")
        )

        assert new_time >= old_time

        print("PASS: updated_at maintained correctly")

        print("\nALL DATABASE SCORING TESTS PASSED!")

    finally:

        # Cleanup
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
    run_test()
