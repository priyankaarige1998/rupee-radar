# RupeeRadar

RupeeRadar is an end-to-end personal finance prototype that analyzes uploaded bank statements and presents spending, recurring payments, categories, and insights.

## Project Status

The repository now includes the Phase 0–3 foundation, statement processing, and analytics:

- FastAPI backend with health endpoint
- React/Vite frontend with CSV upload workflow
- Modular backend directories
- Core Pydantic domain models
- CSV parsing with date, description, amount, debit, credit, and direction detection
- Transaction cleaning, transfer detection, duplicate flags, and data-quality warnings
- In-memory upload-session storage with status, transaction, and deletion endpoints
- Rule-based categorization and recurring-payment detection
- Per-upload financial summaries and deterministic, evidence-backed insights
- Groq configuration with external AI disabled by default
- CSV/XLSX/PDF format declarations
- pytest setup and synthetic fixtures
- Privacy-conscious environment configuration

Phase 1 intentionally processes CSV statements only. XLSX and PDF parsing are delivered in later phases.

Phase 3 summaries are available at `/api/uploads/{upload_id}/summary`. Income and expense totals include validated transactions only; transfers and refunds/reversals are reported separately and excluded from savings calculations. Refunds do not offset the original expense in this summary. Category totals reconcile to total expenses, and a savings rate is unavailable when no income is identified. CSV statements are treated as INR: plain numeric amounts follow that convention, while explicit unsupported currency markers fail amount parsing rather than being combined with INR values.

## Repository Structure

```text
RupeeRadar/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── models/
│   │   ├── parsers/
│   │   ├── cleaning/
│   │   ├── categorization/
│   │   ├── recurrence/
│   │   ├── analytics/
│   │   ├── insights/
│   │   ├── reports/
│   │   └── storage/
│   ├── fixtures/
│   └── tests/
├── frontend/
│   ├── public/
│   └── src/
└── Docs/
```

## Supported MVP Formats
Phase 1 is planned to support:

- CSV
- XLSX
- PDF text extraction

The MVP upload limit is 10 MB. Scanned PDFs may require OCR and are not guaranteed by the foundation.

## Groq Configuration

Groq is optional and disabled by default.

Copy `.env.example` to `.env`, then configure:

```text
GROQ_ENABLED=true
GROQ_API_KEY=your_key
GROQ_MODEL=llama-3.3-70b-versatile
```

Never commit `.env` or real API keys. Sensitive statement fields must be excluded from any future external AI prompts.

## Backend Setup

Python 3.11 or newer is required.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
uvicorn app.main:app --reload
```

The API health endpoint is available at:

```text
http://127.0.0.1:8000/api/health
```

FastAPI documentation:

```text
http://127.0.0.1:8000/docs
```

Run backend tests:

```powershell
cd backend
pytest
```

## Frontend Setup

Node.js 20 or newer is recommended.

```powershell
cd frontend
npm install
npm run dev
```

Open:

```text
http://localhost:5173
```

### Deploying the frontend on Vercel

When the frontend and backend are deployed separately, set `VITE_API_BASE_URL` in the Vercel project to the backend's public origin, for example `https://your-backend.up.railway.app` (no trailing slash), then redeploy. Set Railway's `CORS_ORIGINS` to a JSON list containing the exact Vercel site origin. Leave `VITE_API_BASE_URL` blank for local development, where Vite proxies `/api` to `http://127.0.0.1:8000`.

## Development Principles

- Keep parsing, cleaning, categorization, recurrence, analytics, and reporting modular.
- Preserve original transaction descriptions.
- Use deterministic rules before optional AI assistance.
- Do not count transfers as spending or income unless explicitly resolved.
- Use decimal arithmetic for financial totals.
- Never expose account identifiers or transaction data in logs or public URLs.
- Delete temporary raw and derived statement data explicitly.

## Documentation

- `Docs/context.md`: Project requirements and scope
- `Docs/architecture.md`: Technical architecture
- `Docs/implementation_plan.md`: Phase-wise implementation plan
- `Docs/edge-case.md`: Corner cases and expected behavior
