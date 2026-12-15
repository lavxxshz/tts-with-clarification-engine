# Text-to-SQL Assistant

A web app where you ask questions about an e-commerce database in plain English. A language model turns the question into a read-only SQL `SELECT`, the backend runs it against MySQL, and the results appear in a chat interface.

**Status:** Work in progress. The frontend and backend are deployed and the database is connected. The chat endpoint (`POST /query`) is still being fixed. See [Known issues](#known-issues).

## Live links

- Frontend: https://frontend-five-kappa-xfgaynscjk.vercel.app
- Backend API docs: https://tts-with-clarification-engine-production.up.railway.app/docs
- Health check: https://tts-with-clarification-engine-production.up.railway.app/health

## Architecture

```mermaid
flowchart LR
    U[User browser] --> F[React + Vite frontend<br/>Vercel]
    F -->|HTTPS JSON| B[FastAPI backend<br/>Railway]
    B -->|question + schema| L[LLM API]
    L -->|JSON with SQL| B
    B -->|SELECT only| D[(MySQL 8<br/>Railway)]
    D -->|rows| B
    B -->|answer + rows| F
```

Request flow:

1. The user asks a question in the chat.
2. The backend reads the table and column names from the database.
3. The backend sends the question and schema to the LLM, which returns a JSON object containing the intent and a SQL statement.
4. The backend checks that the SQL is a single `SELECT`. Anything else is rejected.
5. The backend runs the query and returns the SQL and rows to the frontend.

## Tech stack

| Layer | Technology | Why |
|---|---|---|
| Frontend | React, Vite | Fast dev server and simple static deploy |
| Backend | FastAPI, Pydantic | Automatic API docs at `/docs` and typed request models |
| Database access | SQLAlchemy, PyMySQL | Schema inspection and parameter-safe queries |
| Database | MySQL 8 | Familiar relational model with foreign keys |
| LLM | [your provider and model] | [why you chose it] |
| Hosting | Vercel (frontend), Railway (backend and MySQL) | Free-tier friendly, Git-based deploys |

## Database

Seven tables: `regions`, `customers`, `products`, `orders`, `order_items`, `payments`, `employees`. Foreign keys link orders to customers and employees, order items to orders and products, payments to orders, and customers and employees to regions.

## Setup (local)

### Prerequisites

- Python 3.11 or newer
- Node.js LTS
- Docker Desktop

### 1. Start MySQL

```bash
docker run --name ecom-mysql -e MYSQL_ROOT_PASSWORD=<your-local-password> -p 3307:3306 -d mysql:8
docker exec -i ecom-mysql mysql -u root -p<your-local-password> -e "CREATE DATABASE ecommerce;"
docker exec -i ecom-mysql mysql -u root -p<your-local-password> ecommerce < ecommerce.sql
```

`ecommerce.sql` is not committed in this repo. Export it from your own database if you have one, or create the tables and seed data yourself.

### 2. Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
```

Create `backend/.env` (never commit this file):

```
DB_HOST=127.0.0.1
DB_PORT=3307
DB_USER=root
DB_PASSWORD=<your-local-password>
DB_NAME=ecommerce
DB_READONLY_USER=ai_reader
DB_READONLY_PASSWORD=<readonly-password>
LLM_API_KEY=<your-key>
```

Run it:

```bash
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. To point it at your local backend, create `frontend/.env.local`:

```
VITE_API_URL=http://127.0.0.1:8000
```

## Environment variables

Set these in your local `.env` and in the hosting dashboard. Never put values in the code or in Git.

| Variable | Where | Purpose |
|---|---|---|
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` | Backend | MySQL connection |
| `DB_READONLY_USER`, `DB_READONLY_PASSWORD` | Backend | Read-only account for running generated SQL |
| `LLM_API_KEY` | Backend | Key for the language model |
| `CORS_ORIGINS` | Backend | Allowed frontend URL(s), comma-separated, no trailing slash |
| `VITE_API_URL` | Frontend | Backend base URL |

## API

| Method | Path | Description |
|---|---|---|
| GET | `/` | Status message |
| GET | `/health` | Checks the database connection |
| GET | `/schema` | Lists tables, columns, and foreign keys |
| POST | `/query` | Takes `{"question": "..."}` and returns intent, SQL, and rows |

Full interactive docs: https://tts-with-clarification-engine-production.up.railway.app/docs

## Screenshots

Add images to `docs/screenshots/` and reference them here:

```markdown
![Chat](docs/screenshots/chat.png)
![API docs](docs/screenshots/api-docs.png)
```

## Limitations

- Only single `SELECT` statements run. Writes, DDL, and multiple statements are rejected.
- Answers depend on the model's SQL quality. Complex joins or ambiguous questions may return wrong results.
- The schema is small and fixed. Questions about tables that don't exist cannot be answered.
- No authentication. Anyone with the link can use the chat, so don't expose a real production database.
- Free hosting tiers may sleep or run out of credit.

## Known issues

- `POST /query` currently returns an error for some requests. Health and schema endpoints work.
- Production hosting needs the database variables and LLM key set correctly on Railway.

## Security

- Secrets live only in `.env` files and hosting variables. `.env` is in `.gitignore`.
- If a key was ever committed, rotate it, even after removing it from Git history.
