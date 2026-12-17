
import os
import json
import hmac
import hashlib

from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import PlainTextResponse
from dotenv import load_dotenv

from app.messenger import send_messenger_message
from app.services.agent_graph import agent_graph

from app.services.conversation_store import (
    get_or_create_customer,
    get_or_create_conversation,
    get_recent_conversation_history,
    save_message,
    claim_message_for_processing,
    update_message_status,
)

from app.services.lead_store import upsert_lead
from app.services.response_guard import enforce_response_policy


load_dotenv()

app = FastAPI(title="EV Showroom AI")

VERIFY_TOKEN = os.getenv("META_WEBHOOK_VERIFY_TOKEN")
APP_SECRET = os.getenv("META_APP_SECRET")


# --------------------------------------------------
# HOME
# --------------------------------------------------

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

    entries = payload.get("entry", [])

    if not isinstance(entries, list):
        return events

    for entry in entries:

        if not isinstance(entry, dict):
            continue

        page_id = entry.get("id")
        messaging_events = entry.get("messaging", [])

        if not isinstance(messaging_events, list):
            continue

        for messaging_event in messaging_events:

            if not isinstance(messaging_event, dict):
                continue

            message = messaging_event.get("message", {})

            if not isinstance(message, dict):
                message = {}

            # Ignore messages sent by the Page itself.
            if message.get("is_echo"):
                continue

            sender = messaging_event.get("sender", {})
            recipient = messaging_event.get("recipient", {})

            sender_id = (
                sender.get("id")
                if isinstance(sender, dict)
                else None
            )

            recipient_id = (
                recipient.get("id")
                if isinstance(recipient, dict)
                else None
            )

            if not sender_id or not page_id:
                continue

            events.append({
                "page_id": page_id,
                "sender_id": sender_id,
                "recipient_id": recipient_id,
                "message_text": message.get("text"),
                "message_id": message.get("mid"),
                "timestamp": messaging_event.get("timestamp"),
            })

    return events


# --------------------------------------------------
# WEBHOOK STRUCTURE DIAGNOSTICS
# --------------------------------------------------

def log_webhook_structure(payload: dict):

    print("========== WEBHOOK DIAGNOSTICS ==========")

    print("Payload object:", payload.get("object"))

    entries = payload.get("entry", [])

    print(
        "Entry count:",
        len(entries) if isinstance(entries, list) else "Not a list"
    )

    if not isinstance(entries, list):
        print("ERROR: entry is not a list")
        return

    for index, entry in enumerate(entries):

        if not isinstance(entry, dict):
            print(f"Entry {index}: Invalid entry format")
            continue

        print(f"Entry {index} keys:", list(entry.keys()))
        print("Entry Page ID:", entry.get("id"))

        messaging_events = entry.get("messaging", [])

        if not isinstance(messaging_events, list):
            print("Messaging field is not a list")
            continue

        print("Messaging event count:", len(messaging_events))

        for event_index, event in enumerate(messaging_events):

            if not isinstance(event, dict):
                continue

            sender = event.get("sender", {})
            message = event.get("message")

            print(
                f"Messaging event {event_index} keys:",
                list(event.keys())
            )

            print(
                "Has sender:",
                isinstance(sender, dict) and bool(sender.get("id"))
            )

            print(
                "Has message:",
                isinstance(message, dict)
            )

            print(
                "Has postback:",
                isinstance(event.get("postback"), dict)
            )

    print("========== END DIAGNOSTICS ==========")


# --------------------------------------------------
# PROCESS CUSTOMER MESSAGE
# --------------------------------------------------


async def process_customer_message(event: dict):

    page_id = event["page_id"]
    sender_id = event["sender_id"]
    message_text = event.get("message_text")
    meta_message_id = event.get("message_id")

    if not isinstance(message_text, str) or not message_text.strip():
        print("Skipping empty or non-text message.")
        return

    message_text = message_text.strip()

    print("========== CUSTOMER MESSAGE ==========")
    print("Page ID:", page_id)
    print("Customer PSID:", sender_id)
    print("Message:", message_text)
    print("Meta Message ID:", meta_message_id)

    customer_id = None
    conversation_id = None
    db_message_id = None
    detected_intent = None

    fallback_response = (
        "Thank you for contacting ATOZ Auto Hub! "
        "Our team will assist you shortly."
    )

    reply_text = fallback_response

    # --------------------------------------------------
    # 1. CUSTOMER + CONVERSATION + HISTORY + INCOMING
    # --------------------------------------------------

    try:

        customer = get_or_create_customer(
            page_id=page_id,
            sender_id=sender_id
        )

        customer_id = customer["id"]

        conversation = get_or_create_conversation(
            customer_id=customer_id,
            page_id=page_id
        )

        conversation_id = conversation["id"]

        # Load previous completed messages before saving
        # the current incoming message.
        conversation_history = get_recent_conversation_history(
            conversation_id=conversation_id,
            limit=10
        )

        incoming_result = save_message(
            conversation_id=conversation_id,
            content=message_text,
            direction="incoming",
            meta_message_id=meta_message_id
        )

        if incoming_result.get("duplicate"):
            print("Duplicate webhook ignored:", meta_message_id)
            return

        db_message = incoming_result.get("message")

        if not db_message or not db_message.get("id"):
            raise RuntimeError("Incoming message ID was not returned")

        db_message_id = db_message["id"]

        print("Incoming message saved:", db_message_id)

    except Exception as error:

        print("Database initialization failed:", str(error))
        return

    # --------------------------------------------------
    # 2. ATOMIC MESSAGE CLAIM
    # --------------------------------------------------

    try:

        claim_result = claim_message_for_processing(
            db_message_id
        )

        if claim_result is None:
            print(
                "Message could not be claimed. "
                "It may already be processing or completed."
            )
            return

        print(
            "Message claimed successfully. Attempts:",
            claim_result["processing_attempts"]
        )

    except Exception as error:

        print("Atomic message claim failed:", str(error))
        return

    # --------------------------------------------------
    # 3. LANGGRAPH PROCESSING
    # --------------------------------------------------

    try:

        agent_result = await agent_graph.ainvoke({
            "page_id": page_id,
            "sender_id": sender_id,
            "customer_id": customer_id,
            "conversation_id": conversation_id,
            "customer_message": message_text,
            "conversation_history": conversation_history
        })

        detected_intent = agent_result.get("intent")

        generated_response = agent_result.get("response")

        if (
            not isinstance(generated_response, str)
            or not generated_response.strip()
        ):
            raise RuntimeError(
                "LangGraph returned an empty response"
            )

        reply_text = generated_response.strip()

        print("Intent:", detected_intent)
        print("Next action:", agent_result.get("next_action"))
        print("AI response generated.")

        # Persist extracted customer requirements.
        extracted_data = agent_result.get("extracted_data", {})

        if isinstance(extracted_data, dict):

            lead_result = upsert_lead(
                customer_id=customer_id,
                conversation_id=conversation_id,
                extracted_data=extracted_data,
                intent=detected_intent
            )

            print(
                "Lead persistence status:",
                lead_result["status"]
            )

    except Exception as error:

        print("LangGraph processing failed:", str(error))

        reply_text = fallback_response

    # --------------------------------------------------
    # 4. SERVER-SIDE RESPONSE SECURITY
    # --------------------------------------------------

    try:

        reply_text = enforce_response_policy(
            customer_message=message_text,
            intent=detected_intent,
            response=reply_text
        )

        print("Response security check completed.")

    except Exception as error:

        print("Response security validation failed:", str(error))

        reply_text = fallback_response

    # --------------------------------------------------
    # 5. SEND MESSENGER RESPONSE
    # --------------------------------------------------

    try:

        result = await send_messenger_message(
            page_id=page_id,
            recipient_psid=sender_id,
            message_text=reply_text
        )

        print("Messenger reply sent successfully.")

        # --------------------------------------------------
        # 6. SAVE OUTGOING MESSAGE
        # --------------------------------------------------

        meta_response = result if isinstance(result, dict) else {}

        save_message(
            conversation_id=conversation_id,
            content=reply_text,
            direction="outgoing",
            meta_message_id=meta_response.get("message_id")
        )

        print("Outgoing message saved.")

        # --------------------------------------------------
        # 7. MARK INCOMING MESSAGE COMPLETED
        # --------------------------------------------------

        update_message_status(
            message_id=db_message_id,
            status="completed"
        )

        print("Incoming message marked as completed.")

    except Exception as error:

        print(
            "Messenger delivery or persistence failed:",
            str(error)
        )

        try:

            update_message_status(
                message_id=db_message_id,
                status="failed",
                error=str(error)
            )

            print("Incoming message marked as failed.")

        except Exception as status_error:

            print(
                "Unable to update failed message status:",
                str(status_error)
            )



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

    if not isinstance(payload, dict):

        raise HTTPException(
            status_code=400,
            detail="Webhook payload must be a JSON object"
        )

    print("========== VERIFIED MESSENGER WEBHOOK ==========")

    log_webhook_structure(payload)

    events = extract_messenger_events(payload)

    print("Extracted customer events:", len(events))

    if not events:
        print("WARNING: No Messenger message events extracted.")

    scheduled_count = 0

    for event in events:

        print("Received event for Page:", event["page_id"])

        background_tasks.add_task(
            process_customer_message,
            event
        )

        scheduled_count += 1

    print("Background tasks scheduled:", scheduled_count)

    return {
        "status": "received",
        "events_count": len(events),
        "scheduled_count": scheduled_count
    }
