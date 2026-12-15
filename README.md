# Text-to-SQL Assistant

A web app where you ask questions about an e-commerce database in plain English. A language model turns the question into a read-only SQL `SELECT`, the backend runs it against MySQL, and the results appear in a chat interface.

**Status:** The project runs locally end to end. It is partly deployed: the database and backend are hosted on Railway, and the frontend is hosted on Vercel. The hosted chat endpoint (`POST /query`) is still being debugged.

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
2. The backend reads table and column names from the database.
3. The backend sends the question and schema to the LLM, which returns JSON with an intent and a SQL statement.
4. The backend checks that the SQL is a single `SELECT`. Anything else is rejected.
5. The backend runs the query and returns the SQL and rows to the frontend.

## Tech stack

| Layer | Technology | Why |
|---|---|---|
| Frontend | React, Vite | Fast dev server and simple static deploy |
| Backend | FastAPI, Pydantic | Automatic API docs at `/docs` and typed request models |
| Database access | SQLAlchemy, PyMySQL | Schema inspection and parameterized queries |
| Database | MySQL 8 | Familiar relational model with foreign keys |
| LLM | [your provider and model] | [why you chose it] |
| Hosting | Vercel (frontend), Railway (backend and MySQL) | Free-tier friendly, Git-based deploys |

## Database

Seven tables: `regions`, `customers`, `products`, `orders`, `order_items`, `payments`, `employees`. Foreign keys link:
- customers and employees to regions
- orders to customers and employees
- order items to orders and products
- payments to orders

## Setup (local)

### Prerequisites

- Python 3.11 or newer
- Node.js LTS
- Docker Desktop

### 1. Start MySQL

```bash
docker run --name ecom-mysql -e MYSQL_ROOT_PASSWORD=<your-local-password> -p 3307:3306 -d mysql:8
docker exec -i ecom-mysql mysql -u root -p<your-local-password> -e "CREATE DATABASE ecommerce;"
```

Create the tables and seed data yourself, or import your own SQL dump into the `ecommerce` database.

### 2. Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
```

Create `backend/.env`. Never commit this file:

```
DB_HOST=127.0.0.1
DB_PORT=3307
DB_USER=root
DB_PASSWORD=<your-local-password>
DB_NAME=ecommerce
DB_READONLY_USER=ai_reader
DB_READONLY_PASSWORD=<readonly-password>
GROQ_API_KEY=<your-key>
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

Set these in your local `.env` and in the hosting dashboard. Never put values in code or in Git.

| Variable | Where | Purpose |
|---|---|---|
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` | Backend | MySQL connection |
| `DB_READONLY_USER`, `DB_READONLY_PASSWORD` | Backend | Read-only account for running generated SQL |
| `GROQ_API_KEY` | Backend | Key for the language model |
| `CORS_ORIGINS` | Backend | Allowed frontend URL(s), comma-separated, no trailing slash |
| `VITE_API_URL` | Frontend | Backend base URL |

## API

| Method | Path | Description |
|---|---|---|
| GET | `/` | Status message |
| GET | `/health` | Checks the database connection |
| GET | `/schema` | Lists tables, columns, and foreign keys |
| POST | `/query` | Takes `{"question": "..."}` and returns intent, SQL, and rows |

When the backend is running, interactive docs are at `/docs`.

## Screenshots

Screenshots are in `docs/screenshots/`.

![Chat](docs/screenshots/chat.png)
![API docs](docs/screenshots/api-docs.png)

## Known issues

- `POST /query` returns a server error in the hosted version. Health and schema endpoints work.
- The LLM provider configuration is being aligned with the API key in use.
- Hosted deployment requires database variables and the LLM key to be set on the backend service.

## Technology decisions

- **MySQL instead of PostgreSQL:** The schema and seed data were already designed for MySQL, so we kept it rather than rewriting for PostgreSQL.
- **Docker for local MySQL:** The locally installed MySQL would not start because of a file lock. Docker gave a fresh MySQL 8 instance without touching the broken install.
- **Railway for backend and database:** Railway runs FastAPI and MySQL in one project, so service references like `${{MySQL.MYSQLHOST}}` connect them.
- **Vercel for the frontend:** Static Vite builds deploy quickly. The Vercel CLI deployed directly from the local folder when the GitHub import failed.

## Challenges and how we solved them

| Problem | Cause | Solution |
|---|---|---|
| Local MySQL service would not start | Windows file lock (error 32) on the data folder | Ran MySQL 8 in Docker on port 3307 instead |
| Confusing port numbers | Vite (5173), MySQL (3306), and MySQL X Protocol (33060) were mixed up | Learned each port's role and set the correct one for each service |
| Workbench and extension would not connect | Saved connection pointed at the wrong port | Verified the connection with SQL queries inside the container |
| VS Code could not find installed packages | VS Code used a different Python interpreter | Selected the `venv` interpreter and verified with `pip show` |
| Import command failed in PowerShell | PowerShell does not support the `<` redirect | Used Command Prompt, then piped the file through `docker exec` |
| GitHub blocked a push | A `.env` file with an API key was committed | Removed the file from the commit, added a `.gitignore`, and rotated the key |
| Vercel could not import the GitHub repo | GitHub app permissions did not include the repo | Deployed the frontend with the Vercel CLI from the local folder |
| Railway build failed | Railway built from the repo root, which has no app | Set the service root directory to `backend` |
| Railway had no database service | MySQL had not been added to the project | Added MySQL to the same project so variable references resolve |
| Backend crashed on startup | `DB_PORT` was empty because the reference did not resolve | Set the variable and checked the deploy logs |
| Backend connected to `localhost` | `DB_HOST` was empty and the code fell back to a local default | Confirmed the variables saved, then redeployed |
| Backend connected without a password | `DB_PASSWORD` resolved to an empty string | Set the value directly, then redeployed |
| Import dropped with error 2013 | Connection closed during the handshake, mostly during service startup | Retried against the correct public proxy host and port |
| Backend showed a generic 500 error | Railway logs cut off the traceback | Ran the backend locally with uvicorn to see the full error |
| Browser blocked requests | Cross-origin requests were not allowed | Added CORS middleware with a `CORS_ORIGINS` setting |
| LLM calls failed | Config targeted one provider while the key belonged to another | Matching the endpoint, model, and key variable to one provider |

**Lessons learned:**
- Never commit `.env` files, and check `git status` before every commit.
- Environment variable names must match the code exactly.
- Local testing with the same code can reveal errors that hosted logs hide.
- Check that each service runs in the same project before using references between them.

## Security

- Secrets live only in `.env` files and hosting variables. `.env` is in `.gitignore`.
- If a key was ever committed or shared, rotate it, even after removing it from Git history.
