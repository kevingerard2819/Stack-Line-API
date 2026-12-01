# Stackline API

Django REST Framework API for a 24-location warehouse, with database-enforced location ownership, role permissions, inventory operations, movement history, and demo data.

UI source and primary documentation: [Stack-Line](https://github.com/kevingerard2819/Stack-Line). API destination: [Stack-Line-API](https://github.com/kevingerard2819/Stack-Line-API). Both public repositories contain the source code.

## Runtime and setup

Python **3.12** was used for verification. Python 3.12–3.13 is supported. Use a virtual environment.

```sh
python -m venv .venv
# Activate .venv for your shell, then:
pip install -r requirements.txt
python manage.py migrate --noinput
```

Export the six `EVAL_*` variables listed in [.env.example](.env.example), choosing three different disposable passwords of 12–128 characters without whitespace. Example files contain placeholders, not usable credentials. Django reads the process environment directly; `.env` files are not automatically loaded.

```sh
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8000 --noreload
```

Set `SQLITE_PATH` to select a SQLite database file. Its parent directory must exist. An explicit SQLite path takes precedence over `DATABASE_URL`, including during evaluation. Without either variable, local development uses `db.sqlite3`. Setup is transactional and repeatable: users are created or their demo passwords refreshed; the grid, shuttle and historical samples are created if absent; current stock is never reset. Password refresh revokes existing demo sessions. Existing users with conflicting roles cause setup to fail without partial changes. Initial pallet records are only added when the warehouse has no locations.

`evaluation.json` automatically invokes seeding after migrations. The evaluator provides all six credential variables. No reset command is provided.

## Environment

| Variable | Purpose |
| --- | --- |
| `SQLITE_PATH` | Explicit local SQLite file; highest database-selection priority |
| `DATABASE_URL` | Hosted PostgreSQL URL; used when `SQLITE_PATH` is absent |
| `DJANGO_DEBUG` | `true` locally; set `false` for hosting |
| `DJANGO_SECRET_KEY` | Required when debug is false |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated API hostnames, no URL scheme |
| `CORS_ALLOWED_ORIGINS` | Comma-separated exact frontend origins |
| `EVAL_ADMIN_USERNAME`, `EVAL_ADMIN_PASSWORD` | Admin demo setup |
| `EVAL_AUDITOR_USERNAME`, `EVAL_AUDITOR_PASSWORD` | Auditor demo setup |
| `EVAL_TECHNICIAN_USERNAME`, `EVAL_TECHNICIAN_PASSWORD` | Technician demo setup |

## API

Requests and responses use JSON. Protected requests require `Authorization: Token <token>`.

| Method and path | Access | Purpose |
| --- | --- | --- |
| `GET /health/` or `/` | Public | Database connectivity check |
| `POST /api/auth/login/` | Public | `{username,password}` → token; warehouse state supplies the current user |
| `POST /api/auth/logout/` | Authenticated | Revoke token |
| `GET /api/warehouse/` | All roles | Locations with nested pallets, current counts, shuttle, 12 latest movements |
| `POST /api/loads/` | Admin, technician | `{number,barcode,product,quantity,location}` |
| `POST /api/unloads/` | Admin, technician | `{location,pallet_id}`; ID protects against a stale selection |
| `GET /api/analytics/` | Admin, auditor | Seven-day capacity and inspection statistics |
| `GET, POST /api/users/` | Admin | List/create auditor or technician accounts |
| `PATCH /api/users/<id>/` | Admin | Edit/reset password/disable account; admin accounts protected |

An unload releases the location and marks the pallet unloaded; it does not delete the pallet or movement history. Pallet numbers and barcodes are uppercased and unique for the lifetime of all retained records. A1 is not a stored `Location`, so it cannot receive stock.

## Verification and design

The integration suite lives in the UI repository and tests this running API. See its primary README, `DESIGN.md`, `AI_USAGE.md`, and verification results. Run `python manage.py check` and `python manage.py makemigrations --check --dry-run` locally.

## Hosted operation

For Render, see [DEPLOY_RENDER.md](DEPLOY_RENDER.md) and the free-tier `render.yaml` blueprint. The API is deployed at `https://stackline-kevingerard2819-api.onrender.com` with Free PostgreSQL. Readiness and hosted browser workflows, including restart persistence, were verified.

The Render blueprint is the deployment configuration. It installs requirements, applies migrations and seeds demo data during a build, then starts Gunicorn. Ordinary service restarts do not seed or revoke sessions. Supply a durable PostgreSQL `DATABASE_URL`, production settings, the exact CORS origin and demo credentials privately. Local evaluation uses `runserver`; unused Docker and Procfile alternatives are deliberately omitted.

SQLite is supported for evaluation but is not an acceptable hosted database on an ephemeral filesystem. The hosted PostgreSQL deployment was exercised through all three roles and a load/restart/unload sequence; the automated suite was run locally on SQLite. No hardware integration, email delivery, backup service, or scheduled snapshot service is installed.

The chart reads stored sample history for the preceding six UTC dates and live occupancy for today. Missing dates remain missing; existing stored source labels are preserved. Historical snapshot collection is outside this assessment's implemented scope.

Hosted UI/login: [https://stackline-kevingerard2819.onrender.com](https://stackline-kevingerard2819.onrender.com/). Free-tier sleep, 30-day database expiry and non-browser edge challenges are documented in the [UI README](https://github.com/kevingerard2819/Stack-Line/blob/main/README.md).
