from fastapi.testclient import TestClient

import app


def test_health_endpoint():

    client = TestClient(
        app.app
    )

    response = client.get(
        "/docs"
    )

    assert response.status_code == 200