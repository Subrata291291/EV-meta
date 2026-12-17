
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

GRAPH_API_VERSION = "v27.0"

PAGES = {
    "BU4 AUTO Arambagh": os.getenv("META_PAGE_TOKEN_BU4"),
    "ATOZ Auto Hub": os.getenv("META_PAGE_TOKEN_ATOZ"),
}


def check_subscription(page_name, token):

    print(f"\n========== {page_name} ==========")

    if not token:
        print("ERROR: Page token missing in environment")
        return

    url = (
        f"https://graph.facebook.com/"
        f"{GRAPH_API_VERSION}/me/subscribed_apps"
    )

    try:
        response = httpx.get(
            url,
            params={"access_token": token},
            timeout=20
        )

        data = response.json()

        print("HTTP Status:", response.status_code)

        if response.is_error:
            error = data.get("error", {})
            print("API Error:", error.get("message", "Unknown error"))
            return

        apps = data.get("data", [])

        if not apps:
            print("WARNING: No subscribed apps found.")
            return

        for app in apps:
            print("App Name:", app.get("name"))
            print("App ID:", app.get("id"))
            print("Subscribed Fields:", app.get("subscribed_fields", []))

    except Exception as error:
        print("Request failed:", str(error))


for page_name, token in PAGES.items():
    check_subscription(page_name, token)
