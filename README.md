# Vendor Product Aggregation Demo

A proof-of-concept demonstrating unified product ingestion and display from multiple vendor sources.

## What it does

Pulls product data from two sources, normalizes it into a consistent schema, and displays it in a filterable, searchable React UI:

- **Shopify** — fetches products from a Shopify JSON endpoint
- **Google Sheets** — reads a published CSV for supplemental vendor products

The frontend renders a unified catalog with filtering by source/vendor and checkout-type badging (Shop Now, Request Quote, Coupon Code).

## Architecture

```
frontend/          Next.js 15 app (React + Tailwind)
  app/
    components/    ProductCard, FilterBar, SearchBar, CouponModal
    hooks/         useProducts — fetches and normalizes the CSV
    types/         Product type definition

execution/         Python backend (Modal serverless)
  modal_app.py     Modal app — Shopify scraper + Google Sheets writer
  run_local.py     Local runner for dev/testing
  requirements.txt
```

**Data flow:**
```
Modal (Python) → Shopify API → normalize → write to Google Sheet
                                                        ↓
                                          Next.js frontend reads CSV
```

## Local dev setup

### Frontend

```bash
cd frontend
npm install

# Create frontend/.env.local
echo "NEXT_PUBLIC_SHEET_CSV_URL=<your-published-csv-url>" > .env.local

npm run dev
# → http://localhost:3000
```

### Backend (Modal)

Requires a [Modal](https://modal.com) account.

```bash
pip install -r execution/requirements.txt
modal setup

# Create a Modal secret named "hostgpo-google-sheets" with your
# Google service account JSON credentials
modal secret create hostgpo-google-sheets GOOGLE_SERVICE_ACCOUNT_JSON='...'

# Deploy
modal deploy execution/modal_app.py

# Or run locally
python execution/run_local.py
```

## Tech stack

- **Frontend:** Next.js 15, React, Tailwind CSS, TypeScript
- **Backend:** Python 3.11, Modal (serverless), `gspread`, `requests`
- **Data:** Google Sheets (published CSV), Shopify Products JSON endpoint
