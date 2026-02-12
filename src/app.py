from flask import Flask, request, jsonify, send_from_directory, abort
import os
from src.parser import read_file, normalize
from src.classifier import classify_bulk
from src.storage import init_db, save_transactions, load_transactions
from src.storage import insert_transaction, update_transaction, delete_transaction
from datetime import datetime
import io
from openpyxl import Workbook
from flask import send_file
import pandas as pd

app = Flask(__name__, static_folder='../interfaces', static_url_path='/interfaces')

DB_PATH = os.path.abspath('data.sqlite')


@app.route('/', methods=['GET'])
def index():
    # Serve static index.html
    return send_from_directory(os.path.join(app.static_folder), 'index.html')


@app.route('/dashboard', methods=['GET'])
def dashboard():
    return send_from_directory(os.path.join(app.static_folder), 'dashboard.html')


@app.route('/upload', methods=['POST'])
def upload():
    # Accept file upload via multipart/form-data (field 'file')
    if 'file' not in request.files:
        return jsonify({'error': 'file field is required'}), 400
    f = request.files['file']
    if f.filename == '':
        return jsonify({'error': 'no file selected'}), 400

    try:
        raw = read_file(f.read(), f.filename)
        df = normalize(raw)
    except Exception as e:
        return jsonify({'error': str(e)}), 400

    # classify and save
    df['category'] = classify_bulk(df['description'].tolist())
    init_db(DB_PATH)
    save_transactions(DB_PATH, df, category_col='category')

    # aggregations
    by_cat = df.groupby('category')['amount'].sum().reset_index().to_dict(orient='records')
    df['month'] = df['date'].dt.to_period('M').dt.to_timestamp()
    by_month = df.groupby('month')['amount'].sum().reset_index()
    by_month['month'] = by_month['month'].dt.strftime('%Y-%m')
    by_month = by_month.to_dict(orient='records')

    return jsonify({'by_category': by_cat, 'by_month': by_month})


@app.route('/transactions', methods=['GET'])
def transactions():
    if not os.path.exists(DB_PATH):
        return jsonify([])
    df = load_transactions(DB_PATH)
    # ensure date is iso formatted string
    if 'date' in df.columns:
        try:
            df['date'] = pd.to_datetime(df['date']).dt.strftime('%Y-%m-%d')
        except Exception:
            pass
    records = df.to_dict(orient='records')
    return jsonify(records)


@app.route('/transactions', methods=['POST'])
def create_transaction():
    data = request.get_json(force=True)
    if not data:
        return jsonify({'error': 'invalid payload'}), 400
    # accept minimal payload: amount and category. If date or description missing, provide defaults
    date = data.get('date') or datetime.utcnow().strftime('%Y-%m-%d')
    # frontend sends 'descricao' field; map it to DB 'description'
    description = data.get('descricao') or data.get('description') or 'manual entry'
    amount = data.get('amount')
    type_ = data.get('type')
    category = data.get('category')
    if amount is None:
        return jsonify({'error': 'amount is required'}), 400
    # validate category
    allowed = {'Lazer','Alimentação','Educação','Pet','Saúde'}
    if not category or category not in allowed:
        return jsonify({'error': 'invalid category'}), 400
    init_db(DB_PATH)
    try:
        rowid = insert_transaction(DB_PATH, date, description, float(amount), type_, category)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    return jsonify({'id': rowid}), 201


@app.route('/transactions/<int:trans_id>', methods=['PUT'])
def edit_transaction(trans_id: int):
    data = request.get_json(force=True)
    if not data:
        return jsonify({'error': 'invalid payload'}), 400
    # Only allowed fields
    # support 'descricao' from frontend (map to 'description')
    if 'descricao' in data:
        data['description'] = data.pop('descricao')
    allowed = {k: data[k] for k in ['date', 'description', 'amount', 'type', 'category'] if k in data}
    if 'amount' in allowed:
        try:
            allowed['amount'] = float(allowed['amount'])
        except Exception:
            pass
    # validate category if present
    if 'category' in allowed:
        allowed_values = {'Lazer','Alimentação','Educação','Pet','Saúde'}
        if not allowed.get('category') or allowed.get('category') not in allowed_values:
            return jsonify({'error': 'invalid category'}), 400
    try:
        affected = update_transaction(DB_PATH, trans_id, **allowed)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    if affected == 0:
        return jsonify({'error': 'no rows updated'}), 404
    return jsonify({'updated': affected})


@app.route('/transactions/<int:trans_id>', methods=['DELETE'])
def remove_transaction(trans_id: int):
    try:
        affected = delete_transaction(DB_PATH, trans_id)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    if affected == 0:
        return jsonify({'error': 'not found'}), 404
    return jsonify({'deleted': affected})


@app.route('/load_sample', methods=['GET', 'POST'])
def load_sample():
    """Load sample_data/sample.csv into the DB. Useful for demos and initial UI population."""
    sample_path = os.path.abspath('sample_data/sample.csv')
    if not os.path.exists(sample_path):
        return jsonify({'error': 'sample not found'}), 404
    try:
        with open(sample_path, 'rb') as f:
            raw = read_file(f.read(), 'sample.csv')
        df = normalize(raw)
        # classify and save
        df['category'] = classify_bulk(df['description'].tolist())
        init_db(DB_PATH)
        save_transactions(DB_PATH, df, category_col='category')
        return jsonify({'imported': int(len(df))})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/summary', methods=['GET'])
def summary():
    """Return simple financial summary: total income (incoming amounts >0) and current balance (sum of all amounts)."""
    if not os.path.exists(DB_PATH):
        return jsonify({'income': 0.0, 'balance': 0.0})
    df = load_transactions(DB_PATH)
    if df.empty:
        return jsonify({'income': 0.0, 'balance': 0.0})
    # ensure amount is numeric
    try:
        df['amount'] = pd.to_numeric(df['amount'], errors='coerce').fillna(0.0)
    except Exception:
        pass
    income = float(df[df['amount'] > 0]['amount'].sum())
    balance = float(df['amount'].sum())
    # determine month filter if provided
    month_q = request.args.get('month')  # expected YYYY-MM
    recent = []
    try:
        df_dates = df.copy()
        # try to coerce date to datetime for sorting/format
        if 'date' in df_dates.columns:
            df_dates['date'] = pd.to_datetime(df_dates['date'], errors='coerce')
        # if month_q provided, filter to that month
        if month_q:
            try:
                period = pd.Period(month_q, freq='M')
                df_dates = df_dates[df_dates['date'].dt.to_period('M') == period]
            except Exception:
                pass
        df_dates = df_dates.sort_values(by='date', ascending=False)
        rec = df_dates.head(6)
        for _, r in rec.iterrows():
            recent.append({
                'id': int(r.get('id')) if 'id' in r and not pd.isna(r.get('id')) else None,
                'date': r['date'].strftime('%Y-%m-%d') if hasattr(r['date'], 'strftime') else (str(r.get('date')) if not pd.isna(r.get('date')) else None),
                'description': r.get('description'),
                'amount': float(r.get('amount') or 0.0),
                'category': r.get('category')
            })
    except Exception:
        recent = []

    # top categories for current month
    top_categories = []
    try:
        if month_q and 'date' in df.columns:
            # filter to requested month
            try:
                period = pd.Period(month_q, freq='M')
                df['date'] = pd.to_datetime(df['date'], errors='coerce')
                df_month = df[df['date'].dt.to_period('M') == period]
            except Exception:
                df_month = df
        else:
            if 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'], errors='coerce')
                now = pd.Timestamp.now()
                current_period = now.to_period('M')
                df_month = df[df['date'].dt.to_period('M') == current_period]
            else:
                df_month = df
        by_cat = df_month.groupby('category')['amount'].sum().reset_index()
        by_cat = by_cat.sort_values('amount', ascending=False).head(5)
        for _, r in by_cat.iterrows():
            top_categories.append({'category': r['category'], 'amount': float(r['amount'])})
    except Exception:
        top_categories = []

    return jsonify({
        'income': round(income, 2),
        'balance': round(balance, 2),
        'recent': recent,
        'top_categories': top_categories,
    })


@app.route('/months', methods=['GET'])
def months_list():
    """Return list of available months in YYYY-MM format from DB sorted desc."""
    if not os.path.exists(DB_PATH):
        return jsonify([])
    df = load_transactions(DB_PATH)
    if df.empty or 'date' not in df.columns:
        return jsonify([])
    try:
        df['date'] = pd.to_datetime(df['date'], errors='coerce')
        months = df['date'].dt.to_period('M').dropna().unique()
        months = sorted([str(m) for m in months], reverse=True)
        return jsonify(months)
    except Exception:
        return jsonify([])


@app.route('/export_excel', methods=['GET'])
def export_excel():
    """Exporta um arquivo Excel com transações e agregados (categoria, mês)."""
    if not os.path.exists(DB_PATH):
        return jsonify({'error': 'no data'}), 400

    df = load_transactions(DB_PATH)
    if df.empty:
        return jsonify({'error': 'no transactions'}), 400

    # Criar workbook
    wb = Workbook()
    # sheet 1: transactions
    ws1 = wb.active
    ws1.title = 'transactions'
    headers = list(df.columns)
    ws1.append(headers)
    for _, row in df.iterrows():
        # ensure datetimes are formatted as ISO strings
        vals = []
        for c in headers:
            v = row[c]
            if hasattr(v, 'isoformat'):
                vals.append(v.isoformat())
            else:
                vals.append(v)
        ws1.append(vals)

    # sheet 2: by_category
    by_cat = df.groupby('category')['amount'].sum().reset_index()
    ws2 = wb.create_sheet('by_category')
    ws2.append(['category', 'total_amount'])
    for _, r in by_cat.iterrows():
        ws2.append([r['category'], float(r['amount'])])

    # sheet 3: by_month
    # ensure date column parsed
    if 'date' in df.columns:
        df['month'] = pd.to_datetime(df['date']).dt.to_period('M').astype(str)
        by_month = df.groupby('month')['amount'].sum().reset_index()
    else:
        by_month = pd.DataFrame(columns=['month', 'amount'])

    ws3 = wb.create_sheet('by_month')
    ws3.append(['month', 'total_amount'])
    for _, r in by_month.iterrows():
        ws3.append([r['month'], float(r['amount'])])

    # salvar em memória
    bio = io.BytesIO()
    wb.save(bio)
    bio.seek(0)

    return send_file(
        bio,
        as_attachment=True,
        download_name='resumo_gastos.xlsx',
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )


if __name__ == '__main__':
    # Run dev server on localhost:5000
    app.run(host='0.0.0.0', port=5000, debug=True)
