from fastapi.testclient import TestClient

import app


def test_research_endpoint():

    client = TestClient(app.app)

    response = client.post(
        "/research",
        json={
            "company_name": "Microsoft",
            "company_domain": "microsoft.com",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert "markdown" in data

    assert data["markdown"]

    assert isinstance(
        data["markdown"],
        str,
    )