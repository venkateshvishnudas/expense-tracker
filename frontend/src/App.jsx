
import React, { useState, useEffect } from 'react';
import axios from 'axios';

function App() {
    const [expenses, setExpenses] = useState([]);
    const [monthlySummary, setMonthlySummary] = useState({monthlyTotal: 0, dailyBreakdown: {}});

    useEffect(() => {
        fetchExpenses();
        fetchSummary();
    }, []);

    const fetchExpenses = async () => {
        const response = await axios.get("/api/expenses");
        setExpenses(response.data);
    };

    const fetchSummary = async () => {
        const response = await axios.get("/api/summary", {
            params: { month: new Date().getMonth() + 1, year: new Date().getFullYear() }
        });
        setMonthlySummary(response.data);
    };

    return (
        <div className="App container">
            <h1>Expense Tracker</h1>
            <div className="dashboard">
                <h2>Total Monthly Spending: ${monthlySummary.monthlyTotal.toFixed(2)}</h2>
                <h3>Daily Breakdown</h3>
                <ul>
                    {Object.entries(monthlySummary.dailyBreakdown).map(([day, total]) => (
                        <li key={day}>Day: {day}, Total: ${total.toFixed(2)}</li>
                    ))}
                </ul>
            </div>
            <h2>Expenses</h2>
            <table className="expense-table">
                <thead>
                    <tr>
                        <th>Date</th>
                        <th>Category</th>
                        <th>Amount</th>
                        <th>Description</th>
                    </tr>
                </thead>
                <tbody>
                    {expenses.map(expense => (
                        <tr key={expense.id}>
                            <td>{expense.date}</td>
                            <td>{expense.category}</td>
                            <td>${expense.amount.toFixed(2)}</td>
                            <td>{expense.description}</td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
}

export default App;
