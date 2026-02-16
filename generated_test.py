import json
import unittest
from fastapi.testclient import TestClient
from datetime import date
from backend.app.main import app, expenses_db, Expense

class ExpenseAppTestCase(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        expenses_db.clear()

    def test_add_expense(self):
        response = self.client.post("/expenses", json={
                                        "category": "Food",
                                        "amount": 50.0,
                                        "description": "Grocery shopping",
                                        "date": "2023-09-01"
                                     })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("id", data)

    def test_get_expenses(self):
        self.client.post("/expenses", json={
            "category": "Food",
            "amount": 50.0,
            "date": "2023-09-01"
        })
        response = self.client.get("/expenses")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 1)

    def test_get_expenses_with_date_filter(self):
        self.client.post("/expenses", json={
            "category": "Transport",
            "amount": 20.0,
            "date": "2023-09-05"
        })
        self.client.post("/expenses", json={
            "category": "Utilities",
            "amount": 100.0,
            "date": "2023-09-10"
        })
        response = self.client.get("/expenses?start_date=2023-09-06&end_date=2023-09-11")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["category"], "Utilities")

    def test_get_summary(self):
        self.client.post("/expenses", json={
            "category": "Food",
            "amount": 50.0,
            "date": "2023-09-01"
        })
        self.client.post("/expenses", json={
            "category": "Transport",
            "amount": 20.0,
            "date": "2023-09-05"
        })
        response = self.client.get("/summary?month=9&year=2023")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["monthly_total"], 70.0)
        self.assertIn("2023-09-01", data["daily_breakdown"])
        self.assertIn("2023-09-05", data["daily_breakdown"])

    def test_delete_expense(self):
        response = self.client.post("/expenses", json={
            "category": "Food",
            "amount": 50.0,
            "description": "Grocery shopping",
            "date": "2023-09-01"
        })
        expense_id = response.json()["id"]
        response = self.client.delete(f"/expenses/{expense_id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"msg": "Expense deleted"})
        # Verify deletion
        response = self.client.get("/expenses")
        self.assertEqual(len(response.json()), 0)

if __name__ == '__main__':
    unittest.main()