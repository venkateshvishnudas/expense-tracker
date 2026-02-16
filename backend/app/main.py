from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from uuid import uuid4
from datetime import date

app = FastAPI()

class Expense(BaseModel):
    category: str
    amount: float
    description: Optional[str] = None
    date: date

expenses_db: List[Expense] = []

@app.post("/expenses")
def add_expense(expense: Expense):
    expense_id = str(uuid4())
    stored_expense = expense.model_dump()  # Use model_dump instead of dict
    stored_expense['id'] = expense_id
    expenses_db.append(stored_expense)
    return {"id": expense_id}

@app.get("/expenses", response_model=List[Expense])
def get_expenses(start_date: Optional[date] = None, end_date: Optional[date] = None):
    return [Expense(**expense) for expense in expenses_db
            if (start_date is None or expense['date'] >= start_date) and
               (end_date is None or expense['date'] <= end_date)]

@app.get("/summary")
def get_summary(month: int, year: int):
    monthly_expenses = sum(expense['amount'] for expense in expenses_db
                           if expense['date'].month == month and expense['date'].year == year)
    daily_breakdown = {}
    for expense in expenses_db:
        if expense['date'].month == month and expense['date'].year == year:
            day = expense['date'].strftime("%Y-%m-%d")
            if day not in daily_breakdown:
                daily_breakdown[day] = 0.0
            daily_breakdown[day] += expense['amount']
    return {"monthly_total": monthly_expenses, "daily_breakdown": daily_breakdown}

@app.delete("/expenses/{expense_id}")
def delete_expense(expense_id: str):
    global expenses_db
    expenses_db = [expense for expense in expenses_db if expense['id'] != expense_id]
    return {"msg": "Expense deleted"}
