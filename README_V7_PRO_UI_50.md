# V7, Professional UI + Top 50 Sections

This version upgrades the frontend dashboard and makes each major dashboard section request and display up to 50 companies:

- Strongest stocks, Top 50
- Top gainers, Top 50
- Lower risk leaders, Top 50
- All stocks in current filter, Top 50

Important: the included `seed_companies.csv` is still a starter universe. It currently has 78 exchange rows, 39 NSE and 39 BSE. A sector can only show 50 companies when your database actually contains at least 50 companies in that selected sector and exchange filter.

## Recommended first run

From `backend`:

```cmd
python -m pip install --upgrade -r requirements.txt
python scripts/first_run.py --years 3 --exchange ALL
uvicorn app.main:app --reload --port 8000
```

From `frontend`:

```cmd
copy .env.local.example .env.local
npm install
npm run dev
```

Open:

```text
http://localhost:3000
```

## To truly get 50 companies per sector

You need to import a larger official NSE/BSE company master into `backend/data/master_companies_template.csv` format, then run:

```cmd
python scripts/import_companies_csv.py --file data/master_companies.csv
python scripts/repair_yahoo_tickers.py
python scripts/ingest_history.py --years 3 --exchange ALL --full
```

The app is designed to handle larger universes, but it does not fake missing companies. If a sector only has 8 imported companies, that sector table will show 8, not 50.
