
from app.services.database import supabase

try:
    response = (
        supabase
        .table("customers")
        .select("id")
        .limit(1)
        .execute()
    )

    print("Supabase connection successful!")
    print("Database response:", response.data)

except Exception as e:
    print("Supabase connection failed:", str(e))
