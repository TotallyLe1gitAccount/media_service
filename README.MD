# Media Service

Backend service for uploading, validating and managing video files built with FastAPI.

## Features

- Register users and manage sessions with JWTs and rotating refresh tokens.
- Upload, list, inspect and delete videos through the REST API.
- Check file contents with libmagic and extract video metadata with FFprobe.
- Process videos and generate thumbnails with FFmpeg in a Celery worker.
- Store video metadata in PostgreSQL and media files in S3-compatible storage.

## Tech stack

- Backend — Python 3.12–3.13, FastAPI, Pydantic, Uvicorn
- Database — PostgreSQL, SQLAlchemy, asyncpg, Alembic
- Background processing — Celery, Redis, FFmpeg, FFprobe, libmagic
- Storage — boto3, S3, MinIO
- Testing and tools — pytest, pytest-asyncio, Ruff, Git, Docker Compose

## Project structure

```text
backend/         FastAPI backend, worker, migrations, and tests
frontend/        React web client
docs/            Project documentation
recommendations/ Future recommendation system
```

Inside backend/:

```text
API/             Video routes, schemas and dependencies
auth/            Authentication routes and sessions
application/     Use cases and interfaces
domain/          Validation and video state transitions
database/        SQLAlchemy models and repositories
alembic/         Database migrations
infrastructure/  Media processing, task publishing and worker
storage/         S3 adapter and local bucket setup
tests/           Automated tests and local smoke test
celery_app.py    Celery configuration and periodic tasks
main.py          FastAPI entry point
```

## How to run

From the repository root, copy `.env.example` to `.env` and fill in the credentials. Environment
variables take precedence over `.env`. Use `MODE=DEV` for the diagnostic
routes. The default `MODE=PROD` requires a JWT secret of at least 32 bytes
for HS256, 48 for HS384, or 64 for HS512.

```bash
cd backend
pip install -r requirements.txt
alembic upgrade head
uvicorn main:app --reload
```

Set `DATABASE_URL` to the PostgreSQL database used by the API, worker and
Alembic. A standard `postgresql://` URL is accepted alongside
`postgresql+asyncpg://`. To verify the PostgreSQL server certificate and
hostname, use `?sslmode=verify-full` with a trusted CA. The Docker startup
command runs the upgrade before Uvicorn.

Each API or worker process has its own connection pool. Set `DB_POOL_SIZE`
(default 5), `DB_MAX_OVERFLOW` (default 10) and `DB_POOL_TIMEOUT` (default 30
seconds) to fit PostgreSQL's connection budget.

If the database was created by an older app version without Alembic, compare
its full schema with the matching Alembic revision before using
`alembic stamp <revision>`, then run `alembic upgrade head`. For example, a
schema with the three `*_key` columns before the object cleanup migration
corresponds to `9e472d8cf0b1`.

The path-to-key migration preserves existing values. If those values are local
paths, copy the files to object storage and update the corresponding values
with their object keys before relying on them for media access.

## HTTPS demo

Use the [standalone HTTPS profile](deploy/README.md) for a public demo.
The local Compose files below are for loopback development only.

## Local Docker Desktop

Run Docker Compose from the repository root. See also [Docker notes](docs/README.Docker.md).

Copy .env.example to .env on first setup. Set SECRET_KEY and a URL-safe
POSTGRES_PASSWORD. Existing PostgreSQL volumes require their original credentials.
The database and Redis URLs expand from the variables above them in .env.
Keep POSTGRES_HOST=db and REDIS_HOST=redis inside Compose. The local override
keeps PostgreSQL internal. Recreate services with compose up -d after edits.

    docker compose -f docker-compose.yaml -f compose.local.yaml up -d --build
    docker compose -f docker-compose.yaml -f compose.local.yaml logs -f worker
    docker compose -f docker-compose.yaml -f compose.local.yaml exec app python -m tests.smoke_local

Open http://127.0.0.1:8000/docs. See [frontend setup](frontend/README.md) to
open the web client. Local Compose makes MinIO available on loopback port 9000
for playback. Set `MINIO_LOCAL_HOST_PORT` in `.env` if the port is occupied.
The local override uses MinIO on the internal
network, separate PostgreSQL and Redis volumes, and DEV cookies. Do not mix the
two Compose configurations during a run. The smoke test creates a random test
user, generates an H.264 clip, checks rotation and logout, and waits for S3
cleanup. The test user remains in the local database.

For external S3 use docker compose up -d --build with the correct S3 settings
and DATABASE_URL pointing to db:5432. The original pgdata volume is used.
Drain old Redis Streams jobs before switching an existing installation.

## Sessions

Register via POST /auth/register, then POST /auth/login with email and password.
The client receives an access JWT in JSON plus two HttpOnly SameSite=Strict
cookies. Use the same origin or send the access token as a Bearer credential.
POST /auth/refresh rotates the opaque refresh secret atomically in Redis.
POST /auth/logout revokes the session. Access lasts 30 minutes and refresh
lasts 30 days by default, renewed on rotation. PROD requires HTTPS for cookies.
Existing JWTs without a session ID require a fresh login.

## Background video processing

Both GET /videos/ and GET /videos/{video_id} require authentication and only
return the caller’s uploads. A different owner receives 404 for the detail route.
POST /videos/upload validates metadata and decodes the first video frame before storing the original in S3. The
authenticated client polls `GET /videos/mine` while its uploads are queued or
processing. The `processed_path` field contains an object key.
`GET /videos/{video_id}/playback` returns a presigned GET URL for 15 minutes
after checking the authenticated owner and the processed status. The owner-only
`GET /videos/{video_id}/thumbnail` redirects to a signed thumbnail URL.
Use `S3_PLAYBACK_ENDPOINT_URL` when the browser must reach S3 at a different
address from `S3_ENDPOINT_URL`.

Compose runs Celery with Redis databases 0 (broker), 1 (results)
and 2 (sessions). The media.process task uses FFmpeg and a PostgreSQL advisory
lock. Publication failure returns 503 and marks the row failed. A crash between
commit and publication can leave an uploaded row. After confirming no active
job, republish with celery -A celery_app:celery_app call media.process --args='[42]'
using the affected ID. The original is retained until owner deletion.

DELETE /videos/{video_id} removes the row and queues its object keys in the
same transaction. A busy or legacy local video returns 409. Every 30 seconds
Celery Beat schedules media.cleanup for up to 20 keys. S3 failures remain
queued for retry. The local worker embeds Beat, so run only one such scheduler.
No blanket purge of failed uploads, old local paths or unrelated objects runs.

From `backend/`, run `../.venv/Scripts/python.exe -m pytest -q` for unit tests on Windows.

## Linting and formatting

Run both checks from `backend/` with the virtual environment active.

```bash
python -m ruff check .
python -m ruff format --check .
```

Use `python -m ruff format <path>` to format specific files.
