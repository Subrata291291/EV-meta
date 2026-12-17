
import os

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import PlainTextResponse
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="EV Showroom AI")


VERIFY_TOKEN = os.getenv("META_WEBHOOK_VERIFY_TOKEN")


@app.get("/")
def home():
    return {
        "message": "EV Showroom AI Backend is running"
    }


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


@app.post("/webhooks/messenger")
async def receive_message(request: Request):

    body = await request.json()

    print("========== MESSENGER WEBHOOK ==========")
    print(body)

    return {"status": "received"}
