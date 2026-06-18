# Indian Market AI Agent

A full MVP for an NSE and BSE stock analysis dashboard.

It includes:

- FastAPI backend
- SQLite database
- yfinance historical price ingestion
- 3 year metrics and scoring
- NSE and BSE kept separate
- sector filters
- rankings for strongest stocks, top gainers, lower risk stocks
- Ollama integration with `qwen3.5:4b`
- Next.js dashboard
- mock data mode for local smoke testing without internet

## Important investment note

This app is a data-driven analyst assistant. It is not a licensed investment adviser, does not guarantee returns, and should not be treated as a personal buy or sell instruction. The AI uses stored metrics and should be used for research, screening, and risk review.

## Backend setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
```

## Import seed companies

```bash
python scripts/import_companies_csv.py --file data/seed_companies.csv
```

The seed file is a starter list. For most NSE and BSE companies, export or download a master company file, normalize it into `data/master_companies_template.csv` format, then import it with the same script.

## Get real 3 year price data from yfinance

```bash
python scripts/ingest_history.py --years 3 --exchange ALL --full
```

Daily incremental update:

```bash
python scripts/ingest_history.py --years 3 --exchange ALL --incremental
```

## Offline smoke test mode

If yfinance is not installed or you do not have internet, generate realistic mock prices:

```bash
python scripts/seed_mock_prices.py --years 3
```

## Run backend

```bash
uvicorn app.main:app --reload --port 8000
```

Open:

```text
http://localhost:8000/docs
http://localhost:8000/api/health
http://localhost:8000/api/data/status
```

## Ollama and Qwen

Install and run Ollama, then pull the model:

```bash
ollama pull qwen3.5:4b
ollama run qwen3.5:4b
```

The backend talks to:

```text
http://localhost:11434/api/chat
```

Test from backend:

```bash
python scripts/check_ollama.py
```

If Ollama is not running, the app falls back to a deterministic analysis based on scores and metrics, so the route still works.

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Open:

```text
http://localhost:3000
```

Set API base if needed:

```bash
NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run dev
```

## API routes

```text
GET  /api/health
GET  /api/data/status
POST /api/data/refresh?exchange=ALL&years=3&incremental=true&background=true
POST /api/data/rebuild-scores
GET  /api/market/overview?exchange=ALL
GET  /api/stocks?exchange=NSE&sector=IT%20%26%20Technology
GET  /api/stocks/{exchange}/{symbol}
GET  /api/stocks/{exchange}/{symbol}/prices
GET  /api/sectors?exchange=ALL
GET  /api/rankings/strongest?exchange=ALL
GET  /api/rankings/top-gainers?exchange=ALL&period=1Y
GET  /api/rankings/low-risk?exchange=ALL
POST /api/ai/chat
POST /api/ai/analyze-stock
```

Example AI call:

```bash
curl -X POST http://localhost:8000/api/ai/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"حلل RELIANCE و INFY وقولي مين أقوى ومين أخطر","exchange":"NSE","symbols":["RELIANCE","INFY"]}'
```

## How the AI is grounded

The AI does not guess prices. The backend injects these metrics into the Qwen prompt:

- exchange
- sector
- last price
- last trade date
- 1M, 3M, 6M, 1Y, 3Y returns
- volatility
- max drawdown
- RSI
- final score
- risk score
- liquidity score

The model then explains the data and risk. The actual ranking comes from the Python analytics engine.

## Data source warning

`yfinance` is good for an MVP and research. For a paid production product, use a licensed data vendor or official exchange data source.

## Repair Yahoo/BSE tickers

If you imported an older seed file and you see many BSE rows with no data, run:

```bash
python scripts/repair_yahoo_tickers.py
python scripts/ingest_history.py --years 3 --exchange ALL --full
```

Why: many Yahoo Finance BSE pages work better as `SYMBOL.BO`, for example `TCS.BO`, than numeric BSE codes like `532540.BO`. The project now tries both automatically.

To see rows that still have no data:

```bash
python scripts/list_missing_data.py --exchange ALL
```

Tata Motors note: old `TATAMOTORS.NS` can fail on Yahoo. The seed and repair script map the row to `TMCV.NS` / `TMCV.BO` for the current listed Tata Motors entity.


## v4 CORS and status fix

If the browser or a dev tool calls `/status`, the backend now returns a simple OK payload instead of 404.

If AI chat fails with `OPTIONS /api/ai/chat 400`, this version allows localhost frontend origins on any dev port through `BACKEND_CORS_ALLOW_ORIGIN_REGEX`.

Test after starting the backend:

```bash
cd backend
python scripts/check_api_ai.py http://localhost:8000 http://localhost:3000
```

If your frontend is on another port, pass it as the second argument, for example `http://localhost:3001`.

## Clean first run, Windows

Start from the backend folder, not the project root:

```cmd
cd C:\Users\Mohamed\Projects\indian-market-ai-agent-full\indian-market-ai-agent-full\backend
python -m pip install --upgrade -r requirements.txt
python scripts/first_run.py --years 3 --exchange ALL
uvicorn app.main:app --reload --port 8000
```

Then open:

```text
http://localhost:8000/status
```

If `companies`, `prices`, or `metrics` are zero, the AI has no stock data to analyze yet. Run `first_run.py` first.

For Ollama:

```cmd
ollama pull qwen3.5:4b
ollama run qwen3.5:4b
```

The AI endpoint has a short Ollama timeout. If Ollama is not running or the model is slow to load, the API returns a deterministic fallback instead of hanging.
