
import os
import httpx

from dotenv import load_dotenv

load_dotenv()


GRAPH_API_VERSION = "v27.0"

PAGE_TOKENS = {
    page_id: token
    for page_id, token in {
        os.getenv("META_PAGE_ID_BU4"): os.getenv("META_PAGE_TOKEN_BU4"),
        os.getenv("META_PAGE_ID_ATOZ"): os.getenv("META_PAGE_TOKEN_ATOZ"),
    }.items()
    if page_id and token
}


def get_page_access_token(page_id: str):

    token = PAGE_TOKENS.get(page_id)

    if not token:
        raise ValueError(
            f"No Page Access Token configured for Page ID: {page_id}"
        )

    return token


async def send_messenger_message(
    page_id: str,
    recipient_psid: str,
    message_text: str
):

    if not message_text or not message_text.strip():
        raise ValueError("Message text cannot be empty")

    page_token = get_page_access_token(page_id)

    url = (
        f"https://graph.facebook.com/"
        f"{GRAPH_API_VERSION}/{page_id}/messages"
    )

    payload = {
        "recipient": {
            "id": recipient_psid
        },
        "messaging_type": "RESPONSE",
        "message": {
            "text": message_text
        }
    }

    params = {
        "access_token": page_token
    }

    async with httpx.AsyncClient(timeout=20.0) as client:

        response = await client.post(
            url,
            params=params,
            json=payload
        )

        try:
            result = response.json()
        except ValueError:
            result = {"error": "Invalid response from Meta"}

        if response.is_error:
            raise RuntimeError(
                f"Meta Send API failed "
                f"(HTTP {response.status_code}): {result}"
            )

        return result
