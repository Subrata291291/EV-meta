
from app.services.database import supabase


# --------------------------------------------------
# CUSTOMER MANAGEMENT
# --------------------------------------------------

def get_or_create_customer(
    page_id: str,
    sender_id: str
) -> dict:

    if not page_id or not sender_id:
        raise ValueError("page_id and sender_id are required")

    result = (
        supabase.table("customers")
        .select("*")
        .eq("page_id", page_id)
        .eq("facebook_psid", sender_id)
        .limit(1)
        .execute()
    )

    if result.data:
        return result.data[0]

    result = (
        supabase.table("customers")
        .insert({
            "page_id": page_id,
            "facebook_psid": sender_id
        })
        .execute()
    )

    if not result.data:
        raise RuntimeError("Unable to create customer")

    return result.data[0]


# --------------------------------------------------
# CONVERSATION MANAGEMENT
# --------------------------------------------------

def get_or_create_conversation(
    customer_id: str,
    page_id: str
) -> dict:

    if not customer_id or not page_id:
        raise ValueError("customer_id and page_id are required")

    result = (
        supabase.table("conversations")
        .select("*")
        .eq("customer_id", customer_id)
        .eq("page_id", page_id)
        .eq("status", "active")
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )

    if result.data:
        return result.data[0]

    result = (
        supabase.table("conversations")
        .insert({
            "customer_id": customer_id,
            "page_id": page_id,
            "status": "active"
        })
        .execute()
    )

    if not result.data:
        raise RuntimeError("Unable to create conversation")

    return result.data[0]


# --------------------------------------------------
# CONVERSATION HISTORY
# --------------------------------------------------

def get_recent_conversation_history(
    conversation_id: str,
    limit: int = 10
) -> list[dict]:

    if not conversation_id:
        raise ValueError("conversation_id is required")

    limit = max(1, min(limit, 50))

    result = (
        supabase.table("messages")
        .select("direction, content, created_at")
        .eq("conversation_id", conversation_id)
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )

    # Database returns newest first.
    # AI needs chronological order.
    records = list(reversed(result.data or []))

    history = []

    for record in records:

        content = record.get("content")

        if not content:
            continue

        role = (
            "user"
            if record.get("direction") == "incoming"
            else "assistant"
        )

        history.append({
            "role": role,
            "content": content
        })

    return history



def save_message(
    conversation_id: str,
    content: str,
    direction: str,
    meta_message_id: str | None = None,
    message_type: str = "text"
) -> dict:

    if not conversation_id:
        raise ValueError("conversation_id is required")

    if direction not in ("incoming", "outgoing"):
        raise ValueError("Invalid message direction")

    if not content or not content.strip():
        raise ValueError("Message content cannot be empty")

    payload = {
        "conversation_id": conversation_id,
        "direction": direction,
        "message_type": message_type,
        "content": content.strip()
    }

    if meta_message_id:
        payload["meta_message_id"] = meta_message_id

    try:
        result = (
            supabase.table("messages")
            .insert(payload)
            .execute()
        )

        if not result.data:
            raise RuntimeError("Unable to save message")

        return {
            "saved": True,
            "duplicate": False,
            "message": result.data[0]
        }

    except Exception as error:

        # PostgreSQL unique constraint violation.
        # SQLSTATE 23505 means duplicate key.
        error_code = getattr(error, "code", None)

        if error_code == "23505" and meta_message_id:

            existing = (
                supabase.table("messages")
                .select("*")
                .eq("meta_message_id", meta_message_id)
                .limit(1)
                .execute()
            )

            if existing.data:
                return {
                    "saved": False,
                    "duplicate": True,
                    "message": existing.data[0]
                }

        raise
