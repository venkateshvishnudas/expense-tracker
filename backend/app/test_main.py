from fastapi.testclient import TestClient
from .main import app

client = TestClient(app)

def test_add_expense():
    response = client.post("/expenses", json={
        "category": "Food",
        "amount": 10.5,
        "description": "Lunch",
        "date": "2023-10-10"
    })
    assert response.status_code == 200
    assert "id" in response.json()


def test_get_expenses():
    response = client.get("/expenses")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
