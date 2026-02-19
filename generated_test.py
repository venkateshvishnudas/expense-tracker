import pytest
from fastapi.testclient import TestClient
from datetime import date
# Assuming your main.py is in the same directory as this test file
# If main.py is in backend/app/, you might need: from backend.app.main import app, expenses_db, Expense
from main import app, expenses_db, Expense

# Create a TestClient for the FastAPI app
client = TestClient(app)

# Fixture to clear the database before each test
@pytest.fixture(autouse=True)
def clear_db():
    """
    Clears the in-memory database before and after each test
    to ensure test isolation.
    """
    expenses_db.clear()
    yield # Run the test
    expenses_db.clear() # Clean up after the test as well (optional, but good practice)

# --- Test POST /expenses ---

def test_add_expense_success():
    expense_data = {
        "category": "Groceries",
        "amount": 55.50,
        "description": "Weekly shopping",
        "date": "2023-01-15"
    }
    response = client.post("/expenses", json=expense_data)
    assert response.status_code == 200
    response_json = response.json()
    assert "id" in response_json
    new_id = response_json["id"]

    # Verify the expense is added to the in-memory database
    assert len(expenses_db) == 1
    stored_expense = expenses_db[0]
    assert stored_expense.id == new_id
    assert stored_expense.category == "Groceries"
    assert stored_expense.amount == 55.50
    assert stored_expense.description == "Weekly shopping"
    assert stored_expense.date == date(2023, 1, 15)

def test_add_expense_with_optional_field_missing():
    expense_data = {
        "category": "Utilities",
        "amount": 100.00,
        "date": "2023-02-01"
    }
    response = client.post("/expenses", json=expense_data)
    assert response.status_code == 200
    response_json = response.json()
    assert "id" in response_json
    assert len(expenses_db) == 1
    # Check that description is None when not provided
    assert expenses_db[0].description is None

def test_add_expense_missing_required_field_amount():
    expense_data = {
        "category": "Groceries",
        # "amount": 55.50, # Missing
        "description": "Weekly shopping",
        "date": "2023-01-15"
    }
    response = client.post("/expenses", json=expense_data)
    assert response.status_code == 422 # Unprocessable Entity due to Pydantic validation
    assert "amount" in response.json()["detail"][0]["loc"]

def test_add_expense_invalid_amount_type():
    expense_data = {
        "category": "Groceries",
        "amount": "fifty", # Invalid type
        "description": "Weekly shopping",
        "date": "2023-01-15"
    }
    response = client.post("/expenses", json=expense_data)
    assert response.status_code == 422
    assert "amount" in response.json()["detail"][0]["loc"]

def test_add_expense_invalid_date_format():
    expense_data = {
        "category": "Groceries",
        "amount": 50.0,
        "description": "Weekly shopping",
        "date": "15-01-2023" # Invalid format
    }
    response = client.post("/expenses", json=expense_data)
    assert response.status_code == 422
    assert "date" in response.json()["detail"][0]["loc"]


# --- Test GET /expenses ---

def test_get_expenses_empty_db():
    response = client.get("/expenses")
    assert response.status_code == 200
    assert response.json() == []

def test_get_all_expenses_multiple_items():
    # Add some expenses
    expense1_data = {"category": "Food", "amount": 25.0, "description": "Lunch", "date": "2023-03-01"}
    expense2_data = {"category": "Transport", "amount": 10.0, "date": "2023-03-05"}
    expense3_data = {"category": "Entertainment", "amount": 50.0, "description": "Movie", "date": "2023-03-10"}

    post_response1 = client.post("/expenses", json=expense1_data)
    post_response2 = client.post("/expenses", json=expense2_data)
    post_response3 = client.post("/expenses", json=expense3_data)

    id1 = post_response1.json()["id"]
    id2 = post_response2.json()["id"]
    id3 = post_response3.json()["id"]

    response = client.get("/expenses")
    assert response.status_code == 200
    expenses = response.json()
    assert len(expenses) == 3

    expected_expenses_data = [
        {"id": id1, "category": "Food", "amount": 25.0, "description": "Lunch", "date": "2023-03-01"},
        {"id": id2, "category": "Transport", "amount": 10.0, "description": None, "date": "2023-03-05"},
        {"id": id3, "category": "Entertainment", "amount": 50.0, "description": "Movie", "date": "2023-03-10"}
    ]
    # Convert lists of dicts to sets of frozensets for order-independent comparison
    actual_expenses_set = {frozenset(d.items()) for d in expenses}
    expected_expenses_set = {frozenset(d.items()) for d in expected_expenses_data}
    assert actual_expenses_set == expected_expenses_set

def test_get_expenses_with_start_date_filter():
    client.post("/expenses", json={"category": "Food", "amount": 25.0, "date": "2023-03-01"})
    client.post("/expenses", json={"category": "Transport", "amount": 10.0, "date": "2023-03-05"})
    client.post("/expenses", json={"category": "Entertainment", "amount": 50.0, "date": "2023-03-10"})

    response = client.get("/expenses", params={"start_date": "2023-03-05"})
    assert response.status_code == 200
    expenses = response.json()
    assert len(expenses) == 2
    assert all(e["date"] >= "2023-03-05" for e in expenses)
    assert expenses[0]["date"] in ["2023-03-05", "2023-03-10"]
    assert expenses[1]["date"] in ["2023-03-05", "2023-03-10"]

def test_get_expenses_with_end_date_filter():
    client.post("/expenses", json={"category": "Food", "amount": 25.0, "date": "2023-03-01"})
    client.post("/expenses", json={"category": "Transport", "amount": 10.0, "date": "2023-03-05"})
    client.post("/expenses", json={"category": "Entertainment", "amount": 50.0, "date": "2023-03-10"})

    response = client.get("/expenses", params={"end_date": "2023-03-05"})
    assert response.status_code == 200
    expenses = response.json()
    assert len(expenses) == 2
    assert all(e["date"] <= "2023-03-05" for e in expenses)
    assert expenses[0]["date"] in ["2023-03-01", "2023-03-05"]
    assert expenses[1]["date"] in ["2023-03-01", "2023-03-05"]


def test_get_expenses_with_both_date_filters():
    client.post("/expenses", json={"category": "Food", "amount": 25.0, "date": "2023-03-01"})
    client.post("/expenses", json={"category": "Transport", "amount": 10.0, "date": "2023-03-05"})
    client.post("/expenses", json={"category": "Shopping", "amount": 30.0, "date": "2023-03-07"})
    client.post("/expenses", json={"category": "Entertainment", "amount": 50.0, "date": "2023-03-10"})

    response = client.get("/expenses", params={"start_date": "2023-03-05", "end_date": "2023-03-07"})
    assert response.status_code == 200
    expenses = response.json()
    assert len(expenses) == 2
    assert {e["category"] for e in expenses} == {"Transport", "Shopping"}

def test_get_expenses_no_matching_dates():
    client.post("/expenses", json={"category": "Food", "amount": 25.0, "date": "2023-03-01"})
    client.post("/expenses", json={"category": "Transport", "amount": 10.0, "date": "2023-03-05"})

    response = client.get("/expenses", params={"start_date": "2023-04-01", "end_date": "2023-04-30"})
    assert response.status_code == 200
    assert response.json() == []

# --- Test GET /summary ---

def test_get_summary_with_expenses_in_month():
    client.post("/expenses", json={"category": "Groceries", "amount": 50.0, "date": "2023-01-01"})
    client.post("/expenses", json={"category": "Dinner", "amount": 75.0, "date": "2023-01-01"})
    client.post("/expenses", json={"category": "Rent", "amount": 1000.0, "date": "2023-01-05"})
    client.post("/expenses", json={"category": "Transport", "amount": 20.0, "date": "2023-02-10"}) # Different month

    response = client.get("/summary", params={"month": 1, "year": 2023})
    assert response.status_code == 200
    summary = response.json()
    assert summary["monthly_total"] == 50.0 + 75.0 + 1000.0
    assert summary["daily_breakdown"] == {
        "2023-01-01": 125.0,
        "2023-01-05": 1000.0
    }

def test_get_summary_no_expenses_for_specified_month():
    client.post("/expenses", json={"category": "Groceries", "amount": 50.0, "date": "2023-01-01"})
    client.post("/expenses", json={"category": "Transport", "amount": 20.0, "date": "2023-02-10"})

    response = client.get("/summary", params={"month": 3, "year": 2023})
    assert response.status_code == 200
    summary = response.json()
    assert summary["monthly_total"] == 0.0
    assert summary["daily_breakdown"] == {}

def test_get_summary_empty_db_no_expenses():
    response = client.get("/summary", params={"month": 1, "year": 2023})
    assert response.status_code == 200
    summary = response.json()
    assert summary["monthly_total"] == 0.0
    assert summary["daily_breakdown"] == {}

def test_get_summary_with_expenses_different_year():
    client.post("/expenses", json={"category": "Groceries", "amount": 50.0, "date": "2023-01-01"})
    client.post("/expenses", json={"category": "Dinner", "amount": 75.0, "date": "2024-01-01"})

    response = client.get("/summary", params={"month": 1, "year": 2023})
    assert response.status_code == 200
    summary = response.json()
    assert summary["monthly_total"] == 50.0
    assert summary["daily_breakdown"] == {
        "2023-01-01": 50.0
    }

# --- Test DELETE /expenses/{expense_id} ---

def test_delete_expense_success():
    # Add an expense to delete
    post_response = client.post("/expenses", json={"category": "Coffee", "amount": 5.0, "date": "2023-04-01"})
    expense_id = post_response.json()["id"]

    assert len(expenses_db) == 1

    delete_response = client.delete(f"/expenses/{expense_id}")
    assert delete_response.status_code == 200
    assert delete_response.json() == {"msg": "Expense deleted"}

    # Verify the expense is removed
    assert len(expenses_db) == 0

    # Verify GET /expenses returns empty
    get_response = client.get("/expenses")
    assert get_response.status_code == 200
    assert get_response.json() == []

def test_delete_non_existent_expense():
    # Add an expense to ensure DB is not empty, but we'll try to delete a different ID
    client.post("/expenses", json={"category": "Coffee", "amount": 5.0, "date": "2023-04-01"})
    initial_db_size = len(expenses_db) # Should be 1

    non_existent_id = "non-existent-id-12345678901234567890123456789012" # A valid UUID string format, but not in DB
    delete_response = client.delete(f"/expenses/{non_existent_id}")
    assert delete_response.status_code == 200 # Current implementation returns 200 even if not found
    assert delete_response.json() == {"msg": "Expense deleted"} # Message is generic

    # Verify the database size has NOT changed
    assert len(expenses_db) == initial_db_size

def test_delete_one_of_multiple_expenses():
    resp_a = client.post("/expenses", json={"category": "A", "amount": 10.0, "date": "2023-01-01"})
    resp_b = client.post("/expenses", json={"category": "B", "amount": 20.0, "date": "2023-01-02"})
    resp_c = client.post("/expenses", json={"category": "C", "amount": 30.0, "date": "2023-01-03"})

    id_a = resp_a.json()["id"]
    id_b = resp_b.json()["id"]
    id_c = resp_c.json()["id"]

    assert len(expenses_db) == 3

    # Delete expense B
    delete_response = client.delete(f"/expenses/{id_b}")
    assert delete_response.status_code == 200
    assert delete_response.json() == {"msg": "Expense deleted"}

    # Verify only A and C remain
    assert len(expenses_db) == 2
    remaining_ids = {e.id for e in expenses_db}
    assert remaining_ids == {id_a, id_c}

    get_response = client.get("/expenses")
    assert len(get_response.json()) == 2
    assert not any(e["id"] == id_b for e in get_response.json())
    assert any(e["id"] == id_a for e in get_response.json())
    assert any(e["id"] == id_c for e in get_response.json())