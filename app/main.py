
import os
import json
import hmac
import hashlib

from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import PlainTextResponse
from dotenv import load_dotenv

from app.messenger import send_messenger_message


load_dotenv()

app = FastAPI(title="EV Showroom AI")


VERIFY_TOKEN = os.getenv("META_WEBHOOK_VERIFY_TOKEN")
APP_SECRET = os.getenv("META_APP_SECRET")


# Temporary in-memory duplicate protection.
# Production: replace with Supabase persistent storage.
processed_message_ids = set()
MAX_PROCESSED_MESSAGES = 10000


@app.get("/")
def home():
    return {
        "message": "EV Showroom AI Backend is running"
    }


# --------------------------------------------------
# META WEBHOOK VERIFICATION
# --------------------------------------------------

@app.get("/webhooks/messenger")
async def verify_webhook(request: Request):

    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        return PlainTextResponse(challenge or "")

    raise HTTPException(
        status_code=403,
        detail="Webhook verification failed"
    )


# --------------------------------------------------
# MESSENGER EVENT PARSER
# --------------------------------------------------

def extract_messenger_events(payload: dict):

    events = []

    if payload.get("object") != "page":
        return events

    for entry in payload.get("entry", []):

        page_id = entry.get("id")

        for messaging_event in entry.get("messaging", []):

            message = messaging_event.get("message", {})

            # Ignore messages sent by the Page itself.
            if message.get("is_echo"):
                continue

            sender_id = messaging_event.get("sender", {}).get("id")
            recipient_id = messaging_event.get("recipient", {}).get("id")

            if not sender_id or not page_id:
                continue

            events.append({
                "page_id": page_id,
                "sender_id": sender_id,
                "recipient_id": recipient_id,
                "message_text": message.get("text"),
                "message_id": message.get("mid"),
                "timestamp": messaging_event.get("timestamp")
            })

    return events


# --------------------------------------------------
# PROCESS CUSTOMER MESSAGE
# --------------------------------------------------

async def process_customer_message(event: dict):

    page_id = event["page_id"]
    sender_id = event["sender_id"]
    message_text = event["message_text"]
    message_id = event["message_id"]

    # Only process text messages for this first integration.
    if not message_text or not message_text.strip():
        print("Skipping empty or non-text message.")
        return

    # Ignore duplicate deliveries when a message ID is available.
    if message_id:
        if message_id in processed_message_ids:
            print("Duplicate message ignored:", message_id)
            return

        processed_message_ids.add(message_id)

        if len(processed_message_ids) > MAX_PROCESSED_MESSAGES:
            processed_message_ids.clear()

    print("========== CUSTOMER MESSAGE ==========")
    print("Page ID:", page_id)
    print("Customer PSID:", sender_id)
    print("Message:", message_text)
    print("Message ID:", message_id)

    # Temporary fixed reply for integration testing.
    reply_text = (
        "Hello! Welcome to our EV showroom. "
        "Thank you for contacting us. "
        "How can we help you today?"
    )

    try:
        result = await send_messenger_message(
            page_id=page_id,
            recipient_psid=sender_id,
            message_text=reply_text
        )

        print("Messenger reply sent successfully.")
        print("Meta response:", result)

    except Exception as error:
        print("Messenger reply failed:", str(error))


# --------------------------------------------------
# RECEIVE MESSENGER WEBHOOK
# --------------------------------------------------

@app.post("/webhooks/messenger")
async def receive_message(
    request: Request,
    background_tasks: BackgroundTasks
):

    if not APP_SECRET:
        raise HTTPException(
            status_code=500,
            detail="Meta App Secret is not configured"
        )

    body = await request.body()

    signature = request.headers.get("X-Hub-Signature-256")

    if not signature or not signature.startswith("sha256="):
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid signature"
        )

    expected_signature = hmac.new(
        APP_SECRET.encode("utf-8"),
        body,
        hashlib.sha256
    ).hexdigest()

    received_signature = signature.split("=", 1)[1]

    if not hmac.compare_digest(
        expected_signature,
        received_signature
    ):
        raise HTTPException(
            status_code=401,
            detail="Signature verification failed"
        )

    try:
        payload = json.loads(body)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Invalid JSON payload"
        )

    print("========== VERIFIED MESSENGER WEBHOOK ==========")

    events = extract_messenger_events(payload)

    scheduled_count = 0

    for event in events:

        print("Received event for Page:", event["page_id"])

        # Schedule processing after returning webhook response.
        background_tasks.add_task(
            process_customer_message,
            event
        )

        scheduled_count += 1

    return {
        "status": "received",
        "events_count": len(events),
        "scheduled_count": scheduled_count
    }
