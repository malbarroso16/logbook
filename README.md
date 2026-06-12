# Logbook

**A portfolio-grade personal finance tracking API built with Django + Django REST Framework.**

Budget Envelopes · Recurring Transactions · Spending Analytics · Celery Async Tasks · Textual TUI

---

## Screenshots

| Login / Register | Dashboard | Transactions |
|---|---|---|
| ![Auth Screen](docs/assets/Auth-Screen.png) | ![Dashboard](docs/assets/Dashboard.png) | ![Sample Screen](docs/assets/Sample-Screen.png) |

---

## What It Is

Logbook is a self-contained personal finance tracker that demonstrates production-level Django engineering. The backend is a versioned REST API that owns all business logic — budget envelope tracking, recurring transaction scheduling, async PDF report generation, CSV import with deduplication, polymorphic tagging, and full audit history. A Textual TUI consumes the API over HTTP and provides a persistent full-screen terminal application with complete CRUD for all features.

This project was built as a portfolio piece to demonstrate:

- Advanced Django ORM patterns (`annotate`, `aggregate`, `F`, `Q`, `TruncMonth`, `Case/When`)
- Django signals, `django-simple-history` audit trails, and ContentTypes for polymorphic tagging
- Celery workers + Celery Beat for async tasks and DB-driven scheduled jobs
- A complete, independently-testable TUI client with 38 passing tests at 89% coverage

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Docker Compose                          │
│                                                              │
│  ┌──────────┐    ┌──────────────┐    ┌──────────────────┐   │
│  │ PostgreSQL│    │  Django API  │    │  Celery Worker   │   │
│  │  :5432   │◄───│  :8000       │───►│  (PDF, CSV)      │   │
│  └──────────┘    └──────┬───────┘    └──────────────────┘   │
│                         │                                    │
│  ┌──────────┐           │            ┌──────────────────┐   │
│  │  Redis   │◄──────────┘            │  Celery Beat     │   │
│  │  :6379   │                        │  (nightly jobs)  │   │
│  └──────────┘                        └──────────────────┘   │
└─────────────────────────────────────────────────────────────┘
          ▲
          │ HTTP / JWT
          │
┌─────────┴──────────┐
│   Textual TUI       │   runs on the host machine (not in Docker)
│   poetry run logbook│
└────────────────────┘
```

The system is split into three processes:
- **API** (`Django + DRF`) — owns all business logic, the database, and report generation
- **Broker** (`Redis`) — decouples the API from background task workers
- **TUI** (`Textual`) — thin HTTP consumer; no business logic; communicates via JWT-authenticated REST calls

---

## Tech Stack

| Layer | Technology |
|---|---|
| Framework | Django 5.x + Django REST Framework 3.15 |
| Auth | `djangorestframework-simplejwt` (JWT, 24h access / 7d refresh) |
| Task queue | Celery 5.x + Redis 7 |
| Scheduled tasks | `django-celery-beat` (DB-driven PeriodicTask records) |
| Audit trail | `django-simple-history` (auto-generated historical tables) |
| Polymorphic tags | Django ContentTypes + GenericForeignKey |
| PDF reports | ReportLab |
| Rate limiting | `django-ratelimit` (10/min on login, 5/hr on CSV import) |
| TUI | Textual 0.61+ |
| Database | PostgreSQL 16 |
| Testing | pytest + pytest-django + pytest-cov (38 tests, 89% coverage) |
| Linting | Ruff |
| Type checking | mypy + django-stubs + djangorestframework-stubs |
| Dependency management | Poetry |
| Containerisation | Docker + Docker Compose (5 services) |

---

## Quick Start

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- [Python 3.12+](https://www.python.org/downloads/) and [Poetry 1.8+](https://python-poetry.org/)

### 1. Clone and configure

```bash
git clone https://github.com/<your-username>/logbook.git
cd logbook/logbook
cp .env.example .env
# Edit .env and set a strong SECRET_KEY (50+ random characters)
```

### 2. Start the backend

```bash
docker compose up --build -d
```

Wait about 30 seconds, then verify:

```bash
curl http://localhost:8000/api/v1/health
# {"status": "ok", "db": "connected", "redis": "connected"}
```

### 3. Seed default categories (optional)

```bash
docker compose exec api python manage.py seed_categories
docker compose exec api python manage.py seed_recurring_task
```

### 4. Install TUI dependencies and launch

```bash
poetry install
poetry run logbook
```

The full-screen application opens. **Register** on first run, then navigate with Tab/arrow keys.

---

## Running Tests

Tests run locally against the Docker PostgreSQL instance. The `config/settings/test.py` settings file overrides `DB_HOST=127.0.0.1` and sets `CELERY_TASK_ALWAYS_EAGER=True` so no Redis connection is needed.

```bash
# Start the stack (PostgreSQL must be running)
docker compose up -d

# Run the full suite with coverage
poetry run pytest

# Expected: 38 passed, coverage 89%
```

A `test-failures.log` file is written after each run — empty means all tests passed.

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `SECRET_KEY` | — | Django secret key. Must be 50+ random characters. |
| `DEBUG` | `False` | Set `True` for development. Never `True` in production. |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated list of allowed hostnames. |
| `DB_NAME` | `logbook` | PostgreSQL database name. |
| `DB_USER` | `logbook` | PostgreSQL username. |
| `DB_PASSWORD` | `password` | PostgreSQL password. |
| `DB_HOST` | `db` | PostgreSQL host. Use `db` in Docker, `127.0.0.1` locally. |
| `DB_PORT` | `5432` | PostgreSQL port. |
| `CELERY_BROKER_URL` | `redis://redis:6379/1` | Redis broker for Celery. |
| `CELERY_RESULT_BACKEND` | `redis://redis:6379/2` | Redis result backend. |
| `JWT_ACCESS_TOKEN_LIFETIME_HOURS` | `24` | Access token TTL in hours. |
| `JWT_REFRESH_TOKEN_LIFETIME_DAYS` | `7` | Refresh token TTL in days. |
| `REPORTS_DIR` | `/app/reports` | Server-side path for generated PDF reports. |

See `.env.example` for the full template.

---

## API Reference

All endpoints are under `/api/v1/`. Authenticated endpoints require `Authorization: Bearer <access_token>`.

### Authentication

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/auth/register` | No | Create account. Returns JWT pair. |
| `POST` | `/auth/login` | No | Authenticate. Returns JWT pair. Rate-limited: 10/min. |
| `POST` | `/auth/refresh` | No | Refresh access token. |
| `GET`  | `/auth/me` | JWT | Current user profile. |

### Transactions

| Method | Endpoint | Description |
|---|---|---|
| `GET`    | `/transactions/` | List (filters: `from`, `to`, `type`, `source`). Cursor-paginated. |
| `POST`   | `/transactions/` | Create. Body: `{ amount, type, category_id, date, notes? }` |
| `PATCH`  | `/transactions/:id/` | Partial update. Creates history snapshot. |
| `DELETE` | `/transactions/:id/` | Soft delete. Fires budget recalculation signal. |
| `GET`    | `/transactions/:id/history/` | Full `django-simple-history` snapshots. |

### Budget Envelopes

| Method | Endpoint | Description |
|---|---|---|
| `GET`    | `/budgets/` | List with live `spent`, `remaining`, `utilisation_pct` annotations. |
| `POST`   | `/budgets/` | Create. Body: `{ category_id, month, limit_amount }` |
| `PATCH`  | `/budgets/:id/` | Update spending limit. |
| `DELETE` | `/budgets/:id/` | Delete envelope. |

### Categories

| Method | Endpoint | Description |
|---|---|---|
| `GET`  | `/categories/` | List user categories. Returns plain JSON array (no pagination). |
| `POST` | `/categories/` | Create. Body: `{ name, type: "income"\|"expense" }` |

### Notifications

| Method | Endpoint | Description |
|---|---|---|
| `GET`   | `/notifications/` | List alerts (filter: `is_read`). |
| `PATCH` | `/notifications/:id/read/` | Mark single notification read. |
| `POST`  | `/notifications/read-all` | Mark all unread notifications read. |

### Recurring Schedules

| Method | Endpoint | Description |
|---|---|---|
| `GET`    | `/recurring/` | List schedules. |
| `POST`   | `/recurring/` | Create. Body: `{ category, amount, type, frequency, start_date }` |
| `PATCH`  | `/recurring/:id/` | Update amount, type, frequency, notes, or `is_active`. |
| `DELETE` | `/recurring/:id/` | Deactivate (`is_active = False`). Record is preserved. |

### Tags

| Method | Endpoint | Description |
|---|---|---|
| `GET`    | `/tags/` | List user's tags. |
| `POST`   | `/tags/` | Create tag. Body: `{ name }` |
| `PATCH`  | `/tags/:id/` | Rename tag. Body: `{ name }` |
| `DELETE` | `/tags/:id/` | Delete tag and all attachments. |
| `POST`   | `/tags/:id/attach/` | Attach. Body: `{ content_type: "transaction"\|"budget", object_id }` |
| `DELETE` | `/tags/:id/detach/` | Detach. Body: `{ content_type, object_id }` |

### Analytics

All accept `from` and `to` date query params. All calculations done in PostgreSQL — no Python-level aggregation.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/analytics/summary` | `total_income`, `total_expenses`, `net` |
| `GET` | `/analytics/by-category` | Spend per category, sorted descending |
| `GET` | `/analytics/by-month` | Spend per month using `TruncMonth` |
| `GET` | `/analytics/by-tag` | Spend grouped by tag via ContentTypes |

### Reports

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/reports/generate/` | Enqueue PDF generation. Body: `{ month: "YYYY-MM-DD" }` |
| `GET`  | `/reports/:id/` | Poll status. Returns `file_path` when complete. |
| `GET`  | `/reports/` | List all reports. |

### CSV Import

Rate-limited: 5/hour.

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/import/csv/` | Upload CSV file. Returns `{ job_id }`. |
| `GET`  | `/import/:job_id/` | Poll job status (`inserted_rows`, `skipped_rows`, `failed_rows`). |

CSV format: `date,amount,type,category,description`. Rows are deduplicated by SHA-256 hash.

### Health Check

```bash
GET /api/v1/health
# {"status": "ok", "db": "connected", "redis": "connected"}
```

---

## TUI Guide

Launch with:

```bash
poetry run logbook
```

The app stays open until you press **Q**. All feature screens are accessible from the Dashboard without re-typing commands.

### Keyboard Navigation

| Key | Action |
|---|---|
| `Tab` / `Shift+Tab` | Move focus between widgets |
| `Arrow keys` | Navigate DataTable rows or Select options |
| `Enter` | Activate focused button |
| `Escape` | Return to previous screen |
| `Q` | Quit from any screen |

### Screen Map

```
Login / Register
  └── Dashboard
        ├── Transactions   — List · Add · Edit · Delete (soft)
        ├── Budgets        — List (utilisation bars) · Add · Edit · Delete
        ├── Notifications  — Alert list · Mark Selected Read · Mark All Read
        ├── Recurring      — List · Add · Edit · Deactivate
        ├── Analytics      — Summary · By Category (bar chart) · By Month
        ├── Tags           — List · Add · Edit (rename) · Attach · Detach
        ├── Reports        — List · Generate (YYYY-MM input, inline poll)
        └── Import CSV     — File path input · Per-row result table
```

### Month Input Format

Budget and Report month inputs accept **`YYYY-MM`** (e.g. `2026-06`). The TUI appends `-01` automatically before sending to the API.

---

## Management Commands

Run these from a separate terminal window while the stack is running:

```bash
# Seed default system categories
docker compose exec api python manage.py seed_categories

# Register the nightly recurring-transaction Beat task in the database
docker compose exec api python manage.py seed_recurring_task

# Manually trigger recurring transactions for a past date (data recovery)
docker compose exec api python manage.py backfill_recurring --date 2026-06-01

# GDPR-style JSON export for a user
docker compose exec api python manage.py export_user user@example.com

# Create a Django admin superuser
docker compose exec api python manage.py createsuperuser
```

The Django admin is at `http://localhost:8000/admin-logbook/`.

---

## Architectural Decisions

| ADR | Decision | Rationale |
|---|---|---|
| ADR-01 | Django + DRF over FastAPI | Exercises Django-specific patterns (signals, ContentTypes, admin, management commands) not covered by FastAPI |
| ADR-02 | Celery + Redis | Industry-standard task queue; doubles as broker and result backend |
| ADR-03 | `django-celery-beat` (DB-driven schedules) | Per-user recurring schedules cannot be hardcoded in `settings.py`; DB records are runtime-configurable |
| ADR-04 | `django-simple-history` audit trail | Financial records need immutable change logs; the library provides this with zero extra schema design |
| ADR-05 | Django ContentTypes for polymorphic tagging | Single `TagAttachment` model handles any taggable model without schema changes |
| ADR-06 | Django Forms for CSV row validation | Forms are Django's non-HTTP validation layer; using DRF serializers for CSV rows conflates API and pipeline concerns |
| ADR-07 | SHA-256 hash deduplication for CSV import | Idempotent imports; re-uploading the same bank statement never creates duplicate transactions |
| ADR-08 | GitHub Actions CI pipeline | Makes build health visible on GitHub; proves the image builds cleanly on every push |

---

## Known Limitations

- **Report storage:** PDF reports are written to the container's local filesystem (`/app/reports`). Not suitable for multi-replica or ephemeral deployments. The upgrade path is to swap `settings.REPORTS_DIR` for an S3-backed storage backend.
- **History table growth:** `django-simple-history` tables grow unboundedly. Add a retention policy or archiving job in production.
- **CSV import file size:** Limited to 10 MB per upload (`IMPORT_UPLOAD_MAX_SIZE_MB = 10` in settings).
- **TUI is desktop-only:** The Textual client runs as a terminal application on the user's machine. It is not web-accessible.
- **No HTTPS in this config:** The Docker Compose setup uses `runserver` and does not include a reverse proxy. For VPS deployment, add nginx with TLS termination and replace `runserver` with Gunicorn.

---

## Repository Structure

```
logbook/
├── apps/
│   ├── users/          — Custom User model, JWT auth views
│   ├── transactions/   — Transaction (soft delete, history), Category, CategoryViewSet
│   ├── budgets/        — Budget envelopes, Notification alerts, recalculate task
│   ├── recurring/      — RecurringSchedule + nightly Celery Beat task
│   ├── tags/           — Tag + TagAttachment (ContentTypes polymorphic)
│   ├── analytics/      — ORM aggregation views (no models)
│   ├── reports/        — Report model + PDF generation Celery task
│   └── imports/        — ImportJob model + CSV processing Celery task
├── cli/
│   ├── app.py          — LogbookApp root (Textual)
│   ├── cli.py          — Entry point
│   ├── api_client.py   — HTTP wrapper + poll_task() + exception classes
│   ├── config.py       — platformdirs JWT/config storage
│   └── screens/        — One screen per feature (10 screens)
├── config/
│   ├── settings/       — base / development / production / test
│   ├── celery.py       — Celery application
│   └── urls.py         — URL routing
├── docs/assets/        — Screenshots
├── docker-compose.yml  — 5 services: api, db, redis, celery_worker, celery_beat
├── Dockerfile
└── pyproject.toml      — Poetry dependencies + ruff/mypy/pytest config
```

---

*Portfolio project · Django 5 · Python 3.12 · Textual TUI · PostgreSQL · Redis · Celery*
