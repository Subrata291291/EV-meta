
from app.services.database import supabase

test_customer = {
    "page_id": "TEST_PAGE",
    "facebook_psid": "TEST_CUSTOMER_001",
    "customer_name": "Supabase Test Customer",
    "city": "Kolkata"
}

try:
    # INSERT test
    insert_response = (
        supabase
        .table("customers")
        .insert(test_customer)
        .execute()
    )

    customer = insert_response.data[0]
    customer_id = customer["id"]

    print("Customer INSERT successful!")
    print("Customer ID:", customer_id)

    # DELETE test - remove only this test record
    delete_response = (
        supabase
        .table("customers")
        .delete()
        .eq("id", customer_id)
        .execute()
    )

    print("Test customer DELETE successful!")

except Exception as e:
    print("Supabase write test failed:", str(e))
