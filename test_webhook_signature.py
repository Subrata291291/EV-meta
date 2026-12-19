
import os
import hmac
import hashlib

from fastapi.testclient import TestClient

import app.main as main_module


def test_webhook_signature():
    app_secret = "test-meta-app-secret"

    main_module.APP_SECRET = app_secret

    client = TestClient(main_module.app)

    payload = b'{"object":"page","entry":[]}'

    # Generate valid signature
    signature = hmac.new(
        app_secret.encode("utf-8"),
        payload,
        hashlib.sha256
    ).hexdigest()

    headers = {
        "Content-Type": "application/json",
        "X-Hub-Signature-256": f"sha256={signature}"
    }

    # Test valid signature
    response = client.post(
        "/webhooks/messenger",
        content=payload,
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "received"

    # Test invalid signature
    headers["X-Hub-Signature-256"] = "sha256=invalidsignature"

    response = client.post(
        "/webhooks/messenger",
        content=payload,
        headers=headers
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Signature verification failed"

    # Test missing signature
    response = client.post(
        "/webhooks/messenger",
        content=payload
    )

    assert response.status_code == 401

    print("\nWEBHOOK SIGNATURE TEST PASSED!")
