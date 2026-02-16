# Assuming the test file was intended to be Python code

import requests

BASE_URL = 'http://localhost:8000'


# Test for adding an expense
def test_add_expense():
    expense_data = {
        'category': 'Food',
        'amount': 25.5,
        'description': 'Lunch',
        'date': '2023-10-20'
    }
    response = requests.post(f'{BASE_URL}/expenses', json=expense_data)
    assert response.status_code == 200
    json_response = response.json()
    assert 'id' in json_response


# Test for listing expenses
def test_get_expenses():
    response = requests.get(f'{BASE_URL}/expenses')
    assert response.status_code == 200
    json_response = response.json()
    assert isinstance(json_response, list)


# Test for deleting an expense
def test_delete_expense():
    expense_data = {
        'category': 'Transport',
        'amount': 15.0,
        'description': 'Bus fare',
        'date': '2023-10-20'
    }
    response = requests.post(f'{BASE_URL}/expenses', json=expense_data)
    expense_id = response.json()['id']
    delete_response = requests.delete(f'{BASE_URL}/expenses/{expense_id}')
    assert delete_response.status_code == 200

