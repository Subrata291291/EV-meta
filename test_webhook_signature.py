
import os
import hmac
import hashlib
import requests
from dotenv import load_dotenv

load_dotenv()

APP_SECRET = os.getenv("META_APP_SECRET")

url = "http://127.0.0.1:8000/webhooks/messenger"

payload = b'{"object":"page","entry":[]}'

signature = hmac.new(
    APP_SECRET.encode("utf-8"),
    payload,
    hashlib.sha256
).hexdigest()

headers = {
    "Content-Type": "application/json",
    "X-Hub-Signature-256": f"sha256={signature}"
}

response = requests.post(
    url,
    data=payload,
    headers=headers
)

print("VALID SIGNATURE TEST")
print("Status:", response.status_code)
print("Response:", response.json())

# Invalid signature test
headers["X-Hub-Signature-256"] = "sha256=invalidsignature"

response = requests.post(
    url,
    data=payload,
    headers=headers
)

print("\nINVALID SIGNATURE TEST")
print("Status:", response.status_code)
print("Response:", response.json())
