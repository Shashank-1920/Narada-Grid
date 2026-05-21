# VIDWAN — Heritage Temple Geographic Platform

## Setup

```bash
pip install -r requirements.txt
python app.py
```

Then open **http://localhost:5000** in your browser.

---

## Features

- **Upload any CSV** — drop your temple dataset, columns auto-detected
- **Interactive map** — 3 view modes: Cluster / By Region / By Condition
- **Filter panel** — filter by Region, Era, Condition, Deity, Threat, Location
- **Table view** — sortable, searchable grid of all temples
- **Stats panel** — live breakdown bars by region and condition
- **Export CSV** — download filtered results

## Deploying later (after the meeting)

### Option 1 — Render.com (free tier)
1. Push this folder to GitHub
2. Connect repo to render.com
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`

### Option 2 — Railway.app (free tier)
Same steps, Railway auto-detects Flask.

Add `gunicorn` to requirements.txt before deploying:
```
gunicorn>=21.0.0
```
