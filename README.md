# YourBrand

YourBrand is a business-discovery application scaffold with a React + TypeScript
frontend, a FastAPI backend, and PostgreSQL resources.

## Prerequisites

- Node.js and npm
- Python 3.10+
- Docker Compose (for local PostgreSQL)

## Start the database

Set a strong local `POSTGRES_PASSWORD` in the root `.env` file (copy
`.env.example` first). Copy `backend/.env.example` to `backend/.env` and set
`DATABASE_URL` to use the same credentials and the `yourbrand_dev` database.
Replace the sample `SECRET_KEY` before exposing the API beyond local
development. Then start PostgreSQL:

```sh
docker compose up -d db
```

Never commit either `.env` file or expose local database credentials.

## Start the backend

```sh
cd backend
python -m venv .venv
# Activate the virtual environment, then:
pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

The API is available at `http://localhost:8000`; OpenAPI docs are at
`http://localhost:8000/docs`.

To roll back the initial schema, run `alembic downgrade base` from `backend`.
The six database models and relationships live in `backend/app/models/`; the
Alembic revision is the canonical schema definition. The root
`database/schema.sql` points to that migration workflow.

Run database model and constraint tests with:

```sh
python -m unittest discover -s tests
```

Automated tests use an isolated in-memory SQLite database
(`TEST_DATABASE_URL=sqlite://`, the default). Test startup rejects any other
test database URL and redirects the app's database engine to that test
database before importing API modules. Tests do not connect to `DATABASE_URL`.

## Start the frontend

Run these commands from the repository root:

```sh
npm install
npm run dev
```

Vite prints the local frontend URL when the development server starts. The
frontend defaults to `/api/v1`; if you need to override it, copy
`frontend/.env.example` to `frontend/.env` and update `VITE_API_BASE_URL`.
Do not open or copy `frontend/index.html` directly: the React page is rendered
from the TypeScript entry point by Vite. For a production build, run
`npm run build` and serve `frontend/dist` with SPA history fallback enabled.

## Container deployment

The root Compose file deploys PostgreSQL, the FastAPI API, and the built React
frontend. It applies Alembic migrations before starting the API, persists
PostgreSQL data and uploaded images in named volumes, and exposes only the
frontend port. Docker Compose v2 is required.

1. Copy `.env.example` to `.env`. Replace `POSTGRES_PASSWORD` with a
   64-character hexadecimal value and `SECRET_KEY` with a unique random value
   of at least 32 characters. Set `FRONTEND_ORIGIN` to the public HTTPS origin
   used by the browser.
2. Deploy behind a TLS-terminating reverse proxy or hosting load balancer, and
   allow it to reach the configured `FRONTEND_PORT`.
3. From the repository root, run:

   ```sh
   docker compose up --build -d
   docker compose ps
   ```

   The frontend is served on port 8080 by default. It proxies `/api/`,
   `/media/`, and `/health` to the private API container.
4. Back up the `postgres_data` volume regularly. Uploaded images persist in the
   separate `business_uploads` volume and should be included in backups.

Production mode rejects the sample/default signing key and non-HTTPS frontend
origins, and disables the interactive API documentation routes. Do not publish
the database or backend ports directly. To apply a later schema change, rebuild
and restart the backend; its startup command runs `alembic upgrade head` before
serving traffic. Use a single backend instance while startup migrations run.
