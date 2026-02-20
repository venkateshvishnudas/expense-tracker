import pytest
from fastapi.testclient import TestClient
from datetime import date
from typing import Optional
from uuid import uuid4

# Adjust import path if your file structure is different, e.g.,
# from your_project_name.backend.app.main import app, expenses_db, Expense
from backend.app.main import app, expenses_db, Expense # Assuming direct import from backend.app.main

client = TestClient(app)

@pytest.fixture(autouse=True)
def clear_expenses_db():
    """Fixture to clear the expenses_db before each test."""
    expenses_db.clear()
    yield
    # No explicit teardown needed as clear() is done before each test

# Helper function to create an expense directly in the db (for setup scenarios)
def add_expense_to_db(category: str = "Food", amount: float = 50.0,
                     description: Optional[str] = "Groceries", exp_date: str = "2023-01-15") -> Expense:
    new_expense = Expense(
        id=str(uuid4()), # Generate a unique ID for direct db addition
        category=category,
        amount=amount,
        description=description,
        date=date.fromisoformat(exp_date)
    )
    expenses_db.append(new_expense)
    return new_expense

# Helper function to post an expense via the API
def post_expense_api(category: str = "Food", amount: float = 50.0,
                     description: Optional[str] = "Groceries", exp_date: str = "2023-01-15") -> str:
    expense_data = {
        "category": category,
        "amount": amount,
        "description": description,
        "date": exp_date
    }
    response = client.post("/expenses", json=expense_data)
    assert response.status_code == 200
    response_data = response.json()
    assert "id" in response_data
    return response_data["id"]

# --- Test cases for POST /expenses ---

def test_add_expense_success():
    initial_db_size = len(expenses_db)
    expense_data = {
        "category": "Rent",
        "amount": 1200.0,
        "description": "Monthly rent payment",
        "date": "2023-03-01"
    }
    response = client.post("/expenses", json=expense_data)

    assert response.status_code == 200
    response_json = response.json()
    assert "id" in response_json
    assert isinstance(response_json["id"], str)
    assert len(expenses_db) == initial_db_size + 1
    # Verify the expense details in the database
    created_expense = expenses_db[-1] # Last added expense
    assert created_expense.category == "Rent"
    assert created_expense.amount == 1200.0
    assert created_expense.description == "Monthly rent payment"
    assert created_expense.date == date(2023, 3, 1)
    assert created_expense.id == response_json["id"] # Check if the returned ID matches the one in DB

def test_add_expense_without_optional_description():
    expense_data = {
        "category": "Utilities",
        "amount": 75.50,
        "date": "2023-03-10"
    }
    response = client.post("/expenses", json=expense_data)

    assert response.status_code == 200
    response_json = response.json()
    assert "id" in response_json
    assert len(expenses_db) == 1
    created_expense = expenses_db[0]
    assert created_expense.description is None
    assert created_expense.category == "Utilities"
    assert created_expense.amount == 75.50
    assert created_expense.date == date(2023, 3, 10)

def test_add_expense_invalid_payload_missing_field():
    expense_data = {
        "category": "Travel",
        "amount": 300.0
        # Missing "date"
    }
    response = client.post("/expenses", json=expense_data)
    assert response.status_code == 422 # Unprocessable Entity
    assert "field required" in response.json()["detail"][0]["msg"]
    assert len(expenses_db) == 0 # No expense should be added

def test_add_expense_invalid_payload_wrong_type():
    expense_data = {
        "category": "Travel",
        "amount": "not_a_number", # Invalid type
        "date": "2023-03-15"
    }
    response = client.post("/expenses", json=expense_data)
    assert response.status_code == 422
    assert "value is not a valid float" in response.json()["detail"][0]["msg"]
    assert len(expenses_db) == 0 # No expense should be added

# --- Test cases for GET /expenses ---

def test_get_expenses_empty_db():
    response = client.get("/expenses")
    assert response.status_code == 200
    assert response.json() == []

def test_get_expenses_all():
    id1 = post_expense_api(category="Food", amount=25.0, exp_date="2023-01-01", description="Breakfast")
    id2 = post_expense_api(category="Transport", amount=10.0, exp_date="2023-01-05", description="Bus fare")

    response = client.get("/expenses")
    assert response.status_code == 200
    expenses = response.json()
    assert len(expenses) == 2
    # Convert dates in response to date objects for comparison if needed, or compare as strings
    expected_expense1 = {"id": id1, "category": "Food", "amount": 25.0, "description": "Breakfast", "date": "2023-01-01"}
    expected_expense2 = {"id": id2, "category": "Transport", "amount": 10.0, "description": "Bus fare", "date": "2023-01-05"}
    assert expected_expense1 in expenses
    assert expected_expense2 in expenses


def test_get_expenses_filter_start_date():
    post_expense_api(category="Food", amount=25.0, exp_date="2023-01-01", description="Lunch")
    id2 = post_expense_api(category="Transport", amount=10.0, exp_date="2023-01-10", description="Train ticket")
    id3 = post_expense_api(category="Shopping", amount=50.0, exp_date="2023-01-15", description="New shirt")

    response = client.get("/expenses", params={"start_date": "2023-01-10"})
    assert response.status_code == 200
    expenses = response.json()
    assert len(expenses) == 2 # Transport and Shopping
    assert all(e["date"] >= "2023-01-10" for e in expenses)
    # Check if specific IDs are present
    assert any(e["id"] == id2 for e in expenses)
    assert any(e["id"] == id3 for e in expenses)
    assert not any(e["date"] == "2023-01-01" for e in expenses)


def test_get_expenses_filter_end_date():
    id1 = post_expense_api(category="Food", amount=25.0, exp_date="2023-01-01", description="Dinner")
    id2 = post_expense_api(category="Transport", amount=10.0, exp_date="2023-01-05", description="Uber")
    post_expense_api(category="Shopping", amount=50.0, exp_date="2023-01-15", description="Shoes")

    response = client.get("/expenses", params={"end_date": "2023-01-05"})
    assert response.status_code == 200
    expenses = response.json()
    assert len(expenses) == 2 # Food and Transport
    assert all(e["date"] <= "2023-01-05" for e in expenses)
    assert any(e["id"] == id1 for e in expenses)
    assert any(e["id"] == id2 for e in expenses)
    assert not any(e["date"] == "2023-01-15" for e in expenses)


def test_get_expenses_filter_start_and_end_date():
    post_expense_api(category="Food", amount=25.0, exp_date="2023-01-01")
    id2 = post_expense_api(category="Transport", amount=10.0, exp_date="2023-01-10")
    id3 = post_expense_api(category="Shopping", amount=50.0, exp_date="2023-01-12")
    post_expense_api(category="Entertainment", amount=30.0, exp_date="2023-01-20")

    response = client.get("/expenses", params={"start_date": "2023-01-05", "end_date": "2023-01-15"})
    assert response.status_code == 200
    expenses = response.json()
    assert len(expenses) == 2 # Transport, Shopping
    assert all("2023-01-05" <= e["date"] <= "2023-01-15" for e in expenses)
    assert any(e["id"] == id2 for e in expenses)
    assert any(e["id"] == id3 for e in expenses)
    assert not any(e["date"] == "2023-01-01" for e in expenses)
    assert not any(e["date"] == "2023-01-20" for e in expenses)


def test_get_expenses_no_match_date_filter():
    post_expense_api(category="Food", amount=25.0, exp_date="2023-01-01")
    post_expense_api(category="Transport", amount=10.0, exp_date="2023-01-10")

    response = client.get("/expenses", params={"start_date": "2023-02-01", "end_date": "2023-02-28"})
    assert response.status_code == 200
    assert response.json() == []

# --- Test cases for GET /summary ---

def test_get_summary_empty_db():
    response = client.get("/summary", params={"month": 1, "year": 2023})
    assert response.status_code == 200
    assert response.json() == {"monthly_total": 0.0, "daily_breakdown": {}}

def test_get_summary_single_expense():
    add_expense_to_db(category="Food", amount=50.0, exp_date="2023-01-15")
    response = client.get("/summary", params={"month": 1, "year": 2023})
    assert response.status_code == 200
    assert response.json()["monthly_total"] == 50.0
    assert response.json()["daily_breakdown"] == {"2023-01-15": 50.0}

def test_get_summary_multiple_expenses_same_day():
    add_expense_to_db(category="Lunch", amount=15.0, exp_date="2023-02-10")
    add_expense_to_db(category="Dinner", amount=35.0, exp_date="2023-02-10")
    response = client.get("/summary", params={"month": 2, "year": 2023})
    assert response.status_code == 200
    assert response.json()["monthly_total"] == 50.0
    assert response.json()["daily_breakdown"] == {"2023-02-10": 50.0}

def test_get_summary_multiple_expenses_different_days():
    add_expense_to_db(category="Bus", amount=5.0, exp_date="2023-03-01")
    add_expense_to_db(category="Train", amount=12.0, exp_date="2023-03-05")
    add_expense_to_db(category="Taxi", amount=8.0, exp_date="2023-03-05")
    response = client.get("/summary", params={"month": 3, "year": 2023})
    assert response.status_code == 200
    assert response.json()["monthly_total"] == 25.0
    assert response.json()["daily_breakdown"] == {"2023-03-01": 5.0, "2023-03-05": 20.0}

def test_get_summary_with_expenses_other_months_years():
    add_expense_to_db(category="Target Month", amount=100.0, exp_date="2023-04-10")
    add_expense_to_db(category="Target Month", amount=50.0, exp_date="2023-04-11")
    add_expense_to_db(category="Other Month", amount=200.0, exp_date="2023-05-01")
    add_expense_to_db(category="Other Year", amount=300.0, exp_date="2022-04-10")

    response = client.get("/summary", params={"month": 4, "year": 2023})
    assert response.status_code == 200
    assert response.json()["monthly_total"] == 150.0
    assert response.json()["daily_breakdown"] == {"2023-04-10": 100.0, "2023-04-11": 50.0}

def test_get_summary_no_expenses_for_month():
    add_expense_to_db(category="Food", amount=50.0, exp_date="2023-01-15")
    response = client.get("/summary", params={"month": 2, "year": 2023})
    assert response.status_code == 200
    assert response.json() == {"monthly_total": 0.0, "daily_breakdown": {}}

# --- Test cases for DELETE /expenses/{expense_id} ---

def test_delete_expense_success():
    expense_id = post_expense_api(category="Books", amount=30.0, exp_date="2023-06-01")
    assert len(expenses_db) == 1

    response = client.delete(f"/expenses/{expense_id}")
    assert response.status_code == 200
    assert response.json() == {"msg": "Expense deleted"}
    assert len(expenses_db) == 0 # Database should be empty after deletion

def test_delete_non_existent_expense():
    expense_id_to_delete = str(uuid4()) # A random ID not in DB
    existing_expense_id = post_expense_api(category="Groceries", amount=40.0, exp_date="2023-06-05")
    initial_db_size = len(expenses_db)

    response = client.delete(f"/expenses/{expense_id_to_delete}")
    assert response.status_code == 200
    assert response.json() == {"msg": "Expense deleted"} # Current implementation always returns this
    assert len(expenses_db) == initial_db_size # DB size should not change as no expense was deleted
    assert expenses_db[0].id == existing_expense_id # The existing expense should still be there

def test_delete_one_of_many_expenses():
    id1 = post_expense_api(category="A", amount=10.0, exp_date="2023-07-01")
    id2 = post_expense_api(category="B", amount=20.0, exp_date="2023-07-02")
    id3 = post_expense_api(category="C", amount=30.0, exp_date="2023-07-03")

    assert len(expenses_db) == 3

    response = client.delete(f"/expenses/{id2}")
    assert response.status_code == 200
    assert response.json() == {"msg": "Expense deleted"}
    assert len(expenses_db) == 2
    # Verify that id1 and id3 are still present, but id2 is gone
    db_ids = {e.id for e in expenses_db}
    assert id1 in db_ids
    assert id3 in db_ids
    assert id2 not in db_ids
