from flask import Flask, request, jsonify, render_template
from datetime import datetime, date
import json
import os

app = Flask(__name__)

# In-memory storage (resets on restart — for a real app, use SQLite/Postgres)
DATA_FILE = os.path.join(os.path.dirname(__file__), 'data.json')

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    return {
        'transactions': [],
        'assets': [],
        'liabilities': []
    }

def save_data(data):
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

@app.route('/')
def index():
    return render_template('index.html')

# ── TRANSACTIONS ──────────────────────────────────────────────────────────────

@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    data = load_data()
    txs = data['transactions']
    # optional filter by month
    month = request.args.get('month')  # e.g. "2025-04"
    if month:
        txs = [t for t in txs if t['date'].startswith(month)]
    return jsonify(txs)

@app.route('/api/transactions', methods=['POST'])
def add_transaction():
    data = load_data()
    body = request.json
    tx = {
        'id': int(datetime.now().timestamp() * 1000),
        'type': body['type'],        # 'income' | 'expense'
        'category': body['category'],
        'amount': float(body['amount']),
        'description': body.get('description', ''),
        'date': body.get('date', date.today().isoformat())
    }
    data['transactions'].append(tx)
    save_data(data)
    return jsonify(tx), 201

@app.route('/api/transactions/<int:tx_id>', methods=['DELETE'])
def delete_transaction(tx_id):
    data = load_data()
    data['transactions'] = [t for t in data['transactions'] if t['id'] != tx_id]
    save_data(data)
    return jsonify({'ok': True})

# ── ASSETS & LIABILITIES ──────────────────────────────────────────────────────

@app.route('/api/assets', methods=['GET'])
def get_assets():
    data = load_data()
    return jsonify(data['assets'])

@app.route('/api/assets', methods=['POST'])
def add_asset():
    data = load_data()
    body = request.json
    asset = {
        'id': int(datetime.now().timestamp() * 1000),
        'name': body['name'],
        'value': float(body['value']),
        'category': body.get('category', 'other'),
        'note': body.get('note', '')
    }
    data['assets'].append(asset)
    save_data(data)
    return jsonify(asset), 201

@app.route('/api/assets/<int:asset_id>', methods=['DELETE'])
def delete_asset(asset_id):
    data = load_data()
    data['assets'] = [a for a in data['assets'] if a['id'] != asset_id]
    save_data(data)
    return jsonify({'ok': True})

@app.route('/api/liabilities', methods=['GET'])
def get_liabilities():
    data = load_data()
    return jsonify(data['liabilities'])

@app.route('/api/liabilities', methods=['POST'])
def add_liability():
    data = load_data()
    body = request.json
    lib = {
        'id': int(datetime.now().timestamp() * 1000),
        'name': body['name'],
        'value': float(body['value']),
        'category': body.get('category', 'other'),
        'note': body.get('note', '')
    }
    data['liabilities'].append(lib)
    save_data(data)
    return jsonify(lib), 201

@app.route('/api/liabilities/<int:lib_id>', methods=['DELETE'])
def delete_liability(lib_id):
    data = load_data()
    data['liabilities'] = [l for l in data['liabilities'] if l['id'] != lib_id]
    save_data(data)
    return jsonify({'ok': True})

# ── ANALYTICS ─────────────────────────────────────────────────────────────────

@app.route('/api/analytics', methods=['GET'])
def analytics():
    data = load_data()
    txs = data['transactions']

    total_income = sum(t['amount'] for t in txs if t['type'] == 'income')
    total_expense = sum(t['amount'] for t in txs if t['type'] == 'expense')
    net_profit = total_income - total_expense

    total_assets = sum(a['value'] for a in data['assets'])
    total_liabilities = sum(l['value'] for l in data['liabilities'])
    net_worth = total_assets - total_liabilities

    # Category breakdown
    income_by_cat = {}
    expense_by_cat = {}
    for t in txs:
        if t['type'] == 'income':
            income_by_cat[t['category']] = income_by_cat.get(t['category'], 0) + t['amount']
        else:
            expense_by_cat[t['category']] = expense_by_cat.get(t['category'], 0) + t['amount']

    # Monthly trend (last 6 months)
    from collections import defaultdict
    monthly = defaultdict(lambda: {'income': 0, 'expense': 0})
    for t in txs:
        m = t['date'][:7]
        monthly[m][t['type']] += t['amount']
    monthly_sorted = sorted(monthly.items())[-6:]

    # Health score (simple heuristic)
    health = 50
    if total_income > 0:
        ratio = total_expense / total_income
        if ratio < 0.5: health = 95
        elif ratio < 0.7: health = 80
        elif ratio < 0.9: health = 65
        elif ratio < 1.0: health = 50
        else: health = 30
    if net_worth > 0: health = min(100, health + 5)
    if net_worth < 0: health = max(0, health - 10)

    return jsonify({
        'total_income': total_income,
        'total_expense': total_expense,
        'net_profit': net_profit,
        'total_assets': total_assets,
        'total_liabilities': total_liabilities,
        'net_worth': net_worth,
        'income_by_cat': income_by_cat,
        'expense_by_cat': expense_by_cat,
        'monthly_trend': [{'month': m, **v} for m, v in monthly_sorted],
        'health_score': health
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
