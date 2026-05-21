
from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
import json
import os
import io
import re
from collections import Counter
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 32 * 1024 * 1024  # 32MB max upload
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ── Coordinate database for Tamil Nadu locations ──────────────────────────────
COORDS = {
    'Chengalpattu':(12.6924,79.9761),'Uthiramerur':(12.6079,79.7542),
    'Sriperumbudur':(12.9672,79.9436),'Mannargudi':(10.6658,79.4522),
    'Papanasam':(10.9236,79.2718),'Manachanallur':(10.8167,78.8833),
    'Musiri':(10.9522,78.4482),'Arani':(12.6700,79.2800),
    'Vandavasi':(12.5000,79.6200),'Tiruvallur Rural':(13.1430,79.9050),
    'Kumbakonam Outskirts':(10.9600,79.3900),'Madurantakam':(12.4960,79.8930),
    'Needamangalam':(10.7667,79.4500),'Thiruverumbur':(10.8700,78.7300),
    'Lalgudi':(10.8667,78.8167),'Kanchipuram':(12.8342,79.7036),
    'Tiruvannamalai':(12.2253,79.0747),'Vellore':(12.9165,79.1325),
    'Tiruvallur':(13.1430,79.9050),'Thiruttani':(13.1750,79.6170),
    'Pulivanam':(12.5500,79.8000),'Thiruvalangadu':(13.1800,79.8500),
    'Takkolam':(13.0000,79.8000),'Kelambakkam':(12.7840,80.2200),
    'Poonamallee':(13.0460,80.1100),'Kooram':(12.8000,79.9000),
    'Erumaivettipalayam':(11.3500,77.7200),'Sholingur':(13.1180,79.4230),
    'Narthamalai outskirts':(10.9200,78.8700),'Kalavakkam':(12.7000,80.1000),
    'Salavakkam':(12.8500,79.8000),'Tirumalai':(11.0500,78.5500),
    'Tiruvidanthai':(12.5340,80.2140),'Kilputhur':(11.8000,79.1000),
    'Kuvathur':(12.3500,79.9000),'Siyamangalam':(12.7500,79.5500),
    'Maduranthakam':(12.4960,79.8930),'Vilappakkam':(12.5500,79.5000),
    'Melpadi':(13.0200,79.5500),'Arcot':(12.9060,79.3170),
    'Kiranur':(10.9800,78.7500),'Kattur':(10.9000,78.8000),
    'Tiruninravur':(13.1180,80.0530),'Acharapakkam':(12.4890,79.9650),
    'Tirukarugavur Remote':(10.9300,79.3500),'Mamallapuram':(12.6200,80.1930),
    'Panapakkam':(12.9000,79.6000),'Kiliyur':(11.9500,79.4000),
    'Neman':(12.4000,79.8500),'Kaverypakkam':(12.9500,79.8000),
    'Thaiyur':(12.7500,80.1500),'Vallimalai':(12.8000,79.1000),
    'Walajabad':(12.7960,79.8580),'Manimangalam':(12.9000,80.0500),
    'Nangupatti':(10.9000,78.6000),'Kodumbalur':(10.9940,78.7940),
    'Tenneri':(11.8500,79.2000),
    # Generic fallbacks for unknown locations
    'Tamil Nadu':(11.1271,78.6569),
}

CONDITION_COLOR = {
    'Ruined':'#e74c3c','Critically Endangered':'#c0392b',
    'Advanced Decay':'#e67e22','Dilapidated':'#f39c12',
    'Neglected':'#f1c40f','Buried':'#8e44ad',
    'Endangered':'#e74c3c','Buried/Sand Ingress':'#8e44ad',
    'Structural Cracks':'#e67e22','Ruined Vimana':'#e74c3c',
    'Foundations Only':'#c0392b','Structural Distress':'#e67e22',
}

REGION_COLOR = {
    'Chola Mandala':'#e74c3c',
    'Thondaimandala':'#3498db',
    'Pallava Mandala':'#27ae60',
}

# ── In-memory dataset store ───────────────────────────────────────────────────
_dataset = {'df': None, 'filename': None}


def df_to_records(df):
    """Convert dataframe to list of dicts with coordinates injected."""
    import random
    records = []
    for _, row in df.iterrows():
        loc = str(row.get('Location', '')).strip()
        # Try exact match, then fuzzy match
        coords = COORDS.get(loc)
        if not coords:
            # Try partial match
            for k, v in COORDS.items():
                if k.lower() in loc.lower() or loc.lower() in k.lower():
                    coords = v
                    break
        if not coords:
            coords = (11.1271 + random.uniform(-1, 1), 78.6569 + random.uniform(-1, 1))

        lat = coords[0] + random.uniform(-0.018, 0.018)
        lon = coords[1] + random.uniform(-0.018, 0.018)

        rec = {col: str(row[col]) if pd.notna(row[col]) else '' for col in df.columns}
        rec['_lat'] = round(lat, 6)
        rec['_lon'] = round(lon, 6)
        rec['_color'] = CONDITION_COLOR.get(rec.get('Condition', ''), '#95a5a6')
        rec['_region_color'] = REGION_COLOR.get(rec.get('Region', ''), '#95a5a6')
        records.append(rec)
    return records


def get_filter_options(df):
    opts = {}
    for col in ['Region', 'Era', 'Condition', 'Primary Threat', 'Deity', 'Location']:
        if col in df.columns:
            opts[col] = sorted(df[col].dropna().unique().tolist())
    return opts


def get_stats(df):
    stats = {'total': len(df)}
    for col in ['Region', 'Condition', 'Deity', 'Era', 'Primary Threat']:
        if col in df.columns:
            stats[col] = dict(Counter(df[col].dropna()))
    return stats


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    f = request.files['file']
    if not f.filename.endswith('.csv'):
        return jsonify({'error': 'Please upload a CSV file'}), 400

    try:
        df = pd.read_csv(f, encoding='utf-8')
    except Exception:
        try:
            f.seek(0)
            df = pd.read_csv(f, encoding='latin-1')
        except Exception as e:
            return jsonify({'error': f'Could not read CSV: {e}'}), 400

    _dataset['df'] = df
    _dataset['filename'] = secure_filename(f.filename)

    return jsonify({
        'success': True,
        'rows': len(df),
        'columns': list(df.columns),
        'filters': get_filter_options(df),
        'stats': get_stats(df),
    })


@app.route('/api/data', methods=['POST'])
def get_data():
    df = _dataset.get('df')
    if df is None:
        return jsonify({'error': 'No dataset loaded'}), 400

    filters = request.json or {}
    filtered = df.copy()

    for col, vals in filters.items():
        if vals and col in filtered.columns:
            filtered = filtered[filtered[col].isin(vals)]

    records = df_to_records(filtered)
    stats   = get_stats(filtered)

    return jsonify({
        'records': records,
        'total':   len(records),
        'stats':   stats,
    })


@app.route('/api/export', methods=['POST'])
def export():
    df = _dataset.get('df')
    if df is None:
        return jsonify({'error': 'No dataset loaded'}), 400

    filters = request.json or {}
    filtered = df.copy()
    for col, vals in filters.items():
        if vals and col in filtered.columns:
            filtered = filtered[filtered[col].isin(vals)]

    buf = io.StringIO()
    filtered.to_csv(buf, index=False)
    buf.seek(0)
    return send_file(
        io.BytesIO(buf.getvalue().encode()),
        mimetype='text/csv',
        as_attachment=True,
        download_name='filtered_temples.csv'
    )


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print("\n  Narada Grid active!")
    print("  ─────────────────────────────────────")
    print(f"  Open: http://localhost:{port}\n")
    app.run(host='0.0.0.0', port=port, debug=True)
