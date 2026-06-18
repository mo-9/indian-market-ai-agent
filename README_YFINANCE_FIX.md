# yfinance reliability fix

`YFTzMissingError('possibly delisted; no timezone found')` does not always mean the ticker is actually delisted. It often appears when Yahoo Finance times out, rate-limits, blocks the current client, or yfinance is outdated.

## Upgrade dependencies

From the backend folder:

```bash
python -m pip install --upgrade pip
python -m pip install --upgrade -r requirements.txt
```

The project now pins:

```txt
yfinance>=0.2.54
curl_cffi>=0.7.0
```

## Check Yahoo access

```bash
python scripts/check_yfinance.py TATAMOTORS.NS INFY.NS 500209.BO 500325.BO
```

If no ticker works, the issue is almost certainly network/Yahoo/rate-limit, not the tickers.

## Ingest safely

Start with NSE first:

```bash
python scripts/ingest_history.py --years 3 --exchange NSE --full
```

Then BSE:

```bash
python scripts/ingest_history.py --years 3 --exchange BSE --full
```

Some BSE Yahoo tickers may return no data. The system will skip them cleanly and continue.

## Optional emergency fallback

If you want BSE rows to use NSE prices when Yahoo has no BSE data, set this in `.env`:

```env
YFINANCE_BSE_FALLBACK_TO_NSE=true
```

Default is false because using NSE data for BSE rows is not exchange-pure.
