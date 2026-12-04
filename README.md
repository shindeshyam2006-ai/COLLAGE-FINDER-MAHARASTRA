# Maharashtra Engineering College Predictor

A complete, no-login web application helping 11th and 12th standard students in Maharashtra discover realistic B.E./B.Tech admission options across **MHT-CET CAP**, **All India JEE Main CAP**, and **JoSAA (IIT Bombay, VNIT Nagpur, IIIT Pune, IIIT Nagpur)** using **5 consecutive years (2022–2026) of official admission cutoffs**.

## Real Official Data Loaded
- **391 Engineering Colleges** across all 34 Maharashtra districts (387 State CET Cell FE2026 institutes + 4 JoSAA INIs)
- **2,374 Active Engineering Branches** with sanctioned intake & TFWS seat counts
- **381,169 Official Cutoff Rows** parsed from:
  - State CET Cell Maharashtra CAP Rounds I–IV (`MH` and `AI`) PDFs for **2023, 2024, 2025, and 2026**
  - Kaggle `notcostheta/engineering-colleges-in-maharashtra` (`EN22` CAP 2022 allotment dataset, 104,345 rows)
  - JoSAA Official Opening & Closing Ranks (**2022–2026**) for IIT Bombay, VNIT Nagpur, IIIT Pune, IIIT Nagpur
- **Official Fees & Placements**: MahaFRA approved 2026–27 engineering tuition/development fees + official NIRF 2025 rankings and UG 4-Year median salary placements
- **Hidden-Factor Radar**: Automated comparison of 2024 vs 2025 vs 2026 CET Cell institute lists to detect newly autonomous colleges, sharp cutoff surges, and new 2026 institutes

## Folder Structure
```
├── backend/              # FastAPI API, SQLAlchemy models, predictor & ranking services, pytest suite
├── pipeline/             # Official PDF/HTML/CSV parsers, CSV importer, and schema templates
├── data/                 # raw/ (downloaded PDFs/HTMLs), processed/ (CSVs), colleges.db (SQLite)
└── frontend/             # Next.js (App Router) + Tailwind CSS + Recharts mobile-first web app
```

## Setup & Run Locally

### 1. Build SQLite Database from Included Official CSVs
`data/colleges.db` (>100 MB) is built automatically from `data/processed/*.csv` in ~5 seconds:
```bash
python pipeline/import_csv.py data/processed
```

### 2. Backend (FastAPI)
```bash
cd backend
pip install -r requirements.txt
copy .env.example .env   # optional: add GEMINI_API_KEY, NEWS_API_KEY, OPENWEATHER_API_KEY
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Run tests:
```bash
pytest backend/tests/test_predictor.py -v
```

### 3. Re-Import or Add Custom CSV Data
Templates with exact column headers live in `pipeline/templates/`. To reload `data/processed/` (or a custom CSV folder) into SQLite or PostgreSQL (`DATABASE_URL`):
```bash
python pipeline/import_csv.py data/processed
```

### 4. Frontend (Next.js)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000`. Set `NEXT_PUBLIC_API_URL` in production (e.g., Vercel frontend pointing to Render/Railway FastAPI backend).

## Disclaimer
Predictions and 5-year trend forecasts are statistical estimates based on official historical cutoffs (2022–2026). Always verify final rounds, fees, and eligibility on [cetcell.mahacet.org](https://cetcell.mahacet.org/) and [josaa.admissions.nic.in](https://josaa.admissions.nic.in/).
