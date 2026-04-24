<div align="center">

# MarketMitra

**Free, open-source Indian stock portfolio analysis & alerting — multi-user from day one.**

Built for NSE/BSE retail investors who want a self-hosted, privacy-first replacement for paid analytics tools.

</div>

---

## What it does

| Capability | How |
|---|---|
| Portfolio import | CSV (Zerodha / Groww / INDmoney auto-detected), manual entry, broker sync |
| Live quotes & history | `yfinance` for NSE (`.NS`) / BSE (`.BO`) tickers, in-memory TTL cache |
| Stock analysis | RSI, MACD, Bollinger Bands, P/E, fundamentals, rule-based buy/sell/hold |
| Risk analysis | Volatility, max drawdown, beta vs NIFTY, sector concentration |
| News monitoring | RSS from Moneycontrol, ET, LiveMint, Business Standard + FinBERT sentiment |
| IPO tracker | `nsepython`-driven calendar with a transparent 0–100 MarketMitra score |
| Alerts | In-app, Email (your SMTP), Telegram bot (per-user), SMS (logged stub) |
| Scheduling | APScheduler — portfolio scan, news scan, IPO refresh, broker sync |
| AI rationales | Pluggable LLM: Gemini (free tier) / Groq / Ollama / Noop (rule-based) |
| Multi-user | `fastapi-users` + JWT cookies, email/password + Google SSO, email verify, password reset, slowapi rate limiting |
| Compliance | Per-user data isolation, DPDP/GDPR data export & account deletion, financial disclaimer |

---

## Stack

**Backend** Python 3.12, FastAPI, SQLAlchemy 2 (async), Alembic, Pydantic v2, `fastapi-users`, APScheduler, `yfinance`, `nsepython`, `ta`, optional `transformers`+`torch` (FinBERT), `cryptography` (Fernet), `slowapi`.

**Frontend** Vite + React 18 + TypeScript, Tailwind CSS, shadcn/ui, TanStack Query, React Router, React Hook Form + Zod, Recharts, Lucide, sonner.

**Storage** SQLite locally, Postgres in the cloud (auto-detected via `DATABASE_URL`).

**Deploy** Docker Compose (local) and Render free tier (`render.yaml` included).

---

## Project layout

```
MarketMitra/
├─ backend/
│  ├─ app/
│  │  ├─ api/            # REST routers (portfolio, stocks, news, ipos, alerts, brokers, ...)
│  │  ├─ auth/           # fastapi-users wiring, Google OAuth, email templates
│  │  ├─ connectors/     # Broker abstraction + Upstox/AngelOne/INDmoney/Groww
│  │  ├─ core/           # config, db, scheduler, security, rate_limit
│  │  ├─ jobs/           # APScheduler jobs
│  │  ├─ llm/            # Pluggable LLM providers
│  │  ├─ models/         # SQLAlchemy models
│  │  ├─ notifiers/      # In-app / Email / Telegram / SMS-stub + dispatcher
│  │  ├─ schemas/        # Pydantic schemas
│  │  ├─ services/       # Business logic
│  │  └─ main.py
│  ├─ alembic/           # Migrations
│  ├─ Dockerfile
│  ├─ requirements.txt
│  └─ .env.example
├─ frontend/
│  ├─ src/
│  │  ├─ components/{ui,...}
│  │  ├─ contexts/       # AuthContext, ThemeContext
│  │  ├─ lib/            # api, format, utils, query-client
│  │  ├─ pages/{auth,settings,legal,...}
│  │  └─ App.tsx
│  ├─ index.html
│  └─ package.json
├─ docker-compose.yml
├─ render.yaml
└─ README.md
```

---

## Quick start (local, Docker)

```bash
git clone <your fork> MarketMitra && cd MarketMitra
cp backend/.env.example backend/.env
# Generate a Fernet key and paste into APP_FERNET_KEY:
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
docker compose up --build
```

- API: http://localhost:8000 (Swagger at `/docs`)
- App: http://localhost:5173

First user to register becomes a regular user — there is no implicit admin. Verify your email via the link printed to the backend logs (or your real SMTP if configured).

## Quick start (local, no Docker)

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                  # then edit
alembic upgrade head
uvicorn app.main:app --reload

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

---

## Deploying to Render (free)

1. Push this repo to GitHub.
2. In Render → **New → Blueprint** → point at the repo. Render reads `render.yaml`.
3. After services + DB provision, fill in the secrets marked `sync: false`:
   - `APP_BASE_URL` (your frontend URL, e.g. `https://mm-frontend.onrender.com`)
   - `API_BASE_URL` (your backend URL)
   - `APP_FERNET_KEY` (generate as above)
   - `SMTP_*` (Gmail App Password works — see [docs](https://support.google.com/accounts/answer/185833))
   - `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` (optional Google SSO)
   - Broker credentials (only the brokers you want to enable)
   - `LLM_PROVIDER` and corresponding key (or leave as `noop`)
   - `VITE_API_BASE_URL` (frontend → backend)
4. The free tier sleeps after 15 min of idle traffic. APScheduler jobs only fire when the dyno is awake. For 24×7 alerts, run the backend on a small always-on host (Fly.io, Railway, your own VPS).

---

## Configuration cheatsheet

All operator-level secrets go in `backend/.env`. Per-user settings (recipient emails, Telegram bot token, broker tokens, BYO LLM keys) are stored encrypted in the database via the in-app Settings UI.

| Var | Required? | Notes |
|---|---|---|
| `JWT_SECRET` | yes | 32+ random chars |
| `APP_FERNET_KEY` | yes | `Fernet.generate_key()` |
| `DATABASE_URL` | yes | SQLite default; Postgres in cloud |
| `SMTP_*` | optional | Without it, email + verify links log to stdout |
| `GOOGLE_CLIENT_ID`/`SECRET` | optional | Enables "Sign in with Google" |
| `GEMINI_API_KEY` / `GROQ_API_KEY` | optional | Required only if `LLM_PROVIDER` set to that |
| `UPSTOX_*`, `ANGEL_ONE_*` | optional | Required only to enable that broker |
| `ENABLE_FINBERT` | optional | `true` downloads ~500 MB FinBERT — better sentiment |
| `RATE_LIMIT_*` | optional | slowapi syntax (e.g. `5/minute`) |

---

## API endpoints (selected)

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/auth/jwt/login` | Email/password login |
| `POST` | `/auth/register` | Sign up |
| `GET` | `/auth/google/authorize` | Google SSO start (if configured) |
| `GET/POST/PATCH/DELETE` | `/api/portfolio/holdings` | CRUD holdings |
| `POST` | `/api/portfolio/import/preview` | Auto-detect CSV format |
| `POST` | `/api/portfolio/import/commit` | Bulk upsert holdings |
| `GET` | `/api/portfolio/analysis` | Portfolio risk + recommendations |
| `GET` | `/api/stocks/{ticker}` | Quote + fundamentals |
| `GET` | `/api/news` | Filtered news feed |
| `GET` | `/api/ipos?status=upcoming` | IPO calendar |
| `GET` | `/api/alerts` | In-app alert feed |
| `GET/PATCH` | `/api/notifications` | Per-user notification prefs |
| `POST` | `/api/telegram/verify-token` | Telegram wizard step 1 |
| `POST` | `/api/telegram/capture-chat` | Telegram wizard step 3 |
| `GET` | `/api/brokers` | List brokers + connection status |
| `GET` | `/api/brokers/{name}/oauth/start` | OAuth login start |
| `POST` | `/api/brokers/{name}/token` | Paste-token connect |
| `POST` | `/api/brokers/{name}/sync` | Pull latest holdings |
| `GET` | `/api/gdpr/export` | Download all your data |
| `POST` | `/api/gdpr/delete-account` | Hard delete |

---

## Broker connection notes

| Broker | Method | Reality check |
|---|---|---|
| **Upstox** | OAuth | Cleanest path. Register an app on the [Upstox dev portal](https://upstox.com/developer/) and set the redirect URI. |
| **Angel One (SmartAPI)** | Token paste | JWT expires daily — you'll need to re-paste. |
| **INDmoney** | Token paste (limited) | No public retail-broker API; requires KYC + IP whitelist. The connector is wired but `sync` will return a clear error until INDmoney exposes an endpoint. Use CSV import meanwhile. |
| **Groww** | Token paste (paid) | Groww's portfolio API requires a paid Groww API subscription. Free users should use CSV import (auto-detected). |
| **Zerodha (Kite)** | not yet | Adapter slot is reserved; PRs welcome. |

In-app **Settings → Broker help** has a step-by-step guide for each.

---

## Compliance & disclaimers

> ⚠️ **MarketMitra is not a SEBI-registered investment advisor.** Outputs are for educational use only. Past performance does not guarantee future returns. Always consult a qualified advisor before investing.

- **DPDP Act 2023 / GDPR**: data export and account deletion endpoints are first-class. Per-user isolation is enforced by `user_id` on every domain table.
- **Secrets at rest**: broker tokens, Telegram bot tokens and BYO LLM keys are encrypted with Fernet (AES-128) before insert.
- **Auth hardening**: bcrypt password hashing, HTTP-only JWT cookies, slowapi rate limits on auth endpoints.
- **No order placement**: MarketMitra never places trades. Read-only by design.

---

## Development

```bash
# Backend tests (when added)
cd backend && pytest

# New migration after model change
cd backend && alembic revision --autogenerate -m "describe change"
alembic upgrade head

# Frontend production build
cd frontend && npm run build
```

VS Code workspace file `MarketMitra.code-workspace` opens both `backend/` and `frontend/` as multi-root.

---

## License

MIT. See `LICENSE`.

---

## Credits

Data: Yahoo Finance via `yfinance`, NSE via `nsepython`, RSS feeds of Moneycontrol / Economic Times / LiveMint / Business Standard. Sentiment: ProsusAI/finbert. UI primitives: shadcn/ui. Built end-to-end with Cursor.
