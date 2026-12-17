
import uuid

from app.services.database import supabase
from app.services.conversation_store import (
    get_or_create_customer,
    get_or_create_conversation,
)
from app.services.lead_store import upsert_lead


def run_lead_update_test():

    page_id = "TEST_LEAD_UPDATE"
    sender_id = f"TEST_{uuid.uuid4()}"

    customer_id = None
    conversation_id = None

    try:
        print("\n========== LEAD UPDATE TEST ==========")

        # ------------------------------------------
        # 1. CREATE TEST CUSTOMER
        # ------------------------------------------

        customer = get_or_create_customer(
            page_id=page_id,
            sender_id=sender_id
        )

        customer_id = customer["id"]

        print("PASS: Customer created")

        # ------------------------------------------
        # 2. CREATE TEST CONVERSATION
        # ------------------------------------------

        conversation = get_or_create_conversation(
            customer_id=customer_id,
            page_id=page_id
        )

        conversation_id = conversation["id"]

        print("PASS: Conversation created")

        # ------------------------------------------
        # 3. FIRST LEAD UPDATE
        # ------------------------------------------

        first_data = {
            "preferred_model": "BU Star",
            "daily_distance_km": 35
        }

        first_result = upsert_lead(
            customer_id=customer_id,
            conversation_id=conversation_id,
            extracted_data=first_data
        )

        print("First update:", first_result["status"])

        assert first_result["status"] == "created", (
            "First lead should be created"
        )

        print("PASS: Initial lead created")

        # ------------------------------------------
        # 4. SECOND LEAD UPDATE
        # ------------------------------------------

        second_data = {
            "preferred_colour": "Blue"
        }

        second_result = upsert_lead(
            customer_id=customer_id,
            conversation_id=conversation_id,
            extracted_data=second_data
        )

        print("Second update:", second_result["status"])

        assert second_result["status"] == "updated", (
            "Existing lead should be updated"
        )

        print("PASS: Existing lead updated")

        # ------------------------------------------
        # 5. VERIFY MERGED LEAD DATA
        # ------------------------------------------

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

        print("\n========== FINAL LEAD DATA ==========")

        for field, value in lead.items():
            print(f"{field}: {value}")

        # Previous information must remain.
        assert lead["preferred_model"] == "BU Star"
        assert float(lead["daily_distance_km"]) == 35

        # New information must be added.
        assert lead["preferred_colour"] == "Blue"

        print("\nPASS: Previous model information preserved")
        print("PASS: Previous daily distance preserved")
        print("PASS: New preferred colour added")

        # ------------------------------------------
        # 6. VERIFY EMPTY VALUES DO NOT OVERWRITE
        # ------------------------------------------

        empty_update = {
            "preferred_model": None,
            "preferred_colour": "",
            "daily_distance_km": None
        }

        empty_result = upsert_lead(
            customer_id=customer_id,
            conversation_id=conversation_id,
            extracted_data=empty_update
        )

        assert empty_result["status"] == "skipped"

        print("PASS: Empty values did not overwrite existing data")

        print("\nALL LEAD UPDATE TESTS PASSED!")

    finally:

        # ------------------------------------------
        # 7. CLEANUP
        # ------------------------------------------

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
