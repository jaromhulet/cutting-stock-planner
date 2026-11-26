from fastapi.testclient import TestClient
from app import app


client = TestClient(app)


def test_create_plan():

    response = client.post(
        "/create-plan",
        data={
            "stock_length": 6,
            "cut_list": "2, 2, 3, 4"
        }
    )

    assert response.status_code == 200

    assert "Buy 2 pieces of stock." in response.text

    assert "Cut piece" in response.text