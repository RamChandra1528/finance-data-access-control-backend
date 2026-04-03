# Finance Data Processing and Access Control Backend

This is a small backend project for a finance dashboard style system. I kept it pretty practical on purpose: role-based access, CRUD for records, summary APIs for the dashboard, input validation, and SQLite for persistence so it runs easily on a local machine.

I didn’t try to make this look like a huge production system. The assignment felt more about backend thinking and clean structure, so I focused on that instead.

## Stack

- Python 3.11
- FastAPI
- SQLAlchemy
- SQLite

## Why I picked this setup

I went with FastAPI because it lets me move quickly without turning the project into framework boilerplate. SQLite felt like the right tradeoff here too. It keeps the app self-contained, which is useful for an assessment project, and still shows the data modeling and query logic clearly enough.

For auth, I used a mocked header-based approach with `X-User-Id`. I know that’s not real authentication, but I thought it was enough for showing access control without spending half the assignment on token setup.

## Project structure

```text
app/
  auth.py
  db.py
  main.py
  models.py
  schemas.py
  services.py
  routers/
    auth_routes.py
    dashboard.py
    records.py
    users.py
main.py
requirements.txt
```

Roughly how I split things:

- `models.py` holds the SQLAlchemy models and enums
- `schemas.py` handles request/response validation
- `auth.py` is where the mock auth and role checks live
- `services.py` keeps reusable business logic out of route handlers
- `routers/` keeps the API surface grouped by concern

## Roles

I kept the role model simple:

- `viewer`
  - Can read dashboard summary data
- `analyst`
  - Can read records
  - Can read dashboard summary + insights
- `admin`
  - Full access to users and records
  - Can read everything

## Seeded users

On first startup, the app inserts a few demo users so the API is easy to try right away.

| User | Role | Header |
|---|---|---|
| Ava Admin | admin | `X-User-Id: 1` |
| Noah Analyst | analyst | `X-User-Id: 2` |
| Vera Viewer | viewer | `X-User-Id: 3` |
| Ian Inactive | viewer, inactive | `X-User-Id: 4` |

The inactive user is there mainly so the access checks are easier to demonstrate.

## Setup

This repo includes a `.python-version` file pinned to `3.11` so local/dev and hosted builds stay on the intended runtime.

Create a virtual environment if you want, then install requirements:

```bash
pip install -r requirements.txt
```

Run the server:

```bash
uvicorn main:app --reload
```

Then open:

```text
http://127.0.0.1:8000/docs
```

## API overview

### Auth / session info

- `GET /api/auth/me`

Returns the current mock-authenticated user and a small list of allowed actions.

### Users

- `POST /api/users`
- `GET /api/users`
- `GET /api/users/{user_id}`
- `PATCH /api/users/{user_id}`
- `DELETE /api/users/{user_id}`

Notes:

- These routes are admin-only
- Delete is handled as deactivation by setting `is_active = false`
- I blocked an admin from deactivating their own current session user just to avoid a weird self-lockout case

### Financial records

- `POST /api/records`
- `GET /api/records`
- `GET /api/records/{record_id}`
- `PATCH /api/records/{record_id}`
- `DELETE /api/records/{record_id}`

Supported filters on `GET /api/records`:

- `start_date`
- `end_date`
- `category`
- `type`
- `page`
- `page_size`

Notes:

- Analysts and admins can read records
- Only admins can create, update, or delete
- Delete is implemented as soft delete with `is_deleted`

### Dashboard

- `GET /api/dashboard/summary`
- `GET /api/dashboard/insights`

`summary` includes:

- total income
- total expenses
- net balance
- record count
- recent activity

`insights` includes:

- category-wise totals
- monthly trends

## Example requests

Get the current admin user:

```bash
curl -H "X-User-Id: 1" http://127.0.0.1:8000/api/auth/me
```

Create a record as admin:

```bash
curl -X POST http://127.0.0.1:8000/api/records \
  -H "Content-Type: application/json" \
  -H "X-User-Id: 1" \
  -d "{\"amount\": 1200.00, \"type\": \"expense\", \"category\": \"Utilities\", \"entry_date\": \"2026-04-02\", \"notes\": \"Electricity and internet\"}"
```

List expense records as analyst:

```bash
curl "http://127.0.0.1:8000/api/records?type=expense&page=1&page_size=5" \
  -H "X-User-Id: 2"
```

Read dashboard summary as viewer:

```bash
curl -H "X-User-Id: 3" http://127.0.0.1:8000/api/dashboard/summary
```

## Validation and error handling

A few things I made sure to cover:

- required field validation through Pydantic
- positive-only amounts
- sensible string cleanup for category and notes
- `404` for missing users/records
- `409` for duplicate user emails
- `403` when a role is not allowed to do something
- `401` when the auth header is missing or invalid
- `400` for invalid filter combinations like `start_date > end_date`
- custom `422` response shape for request validation errors

## Assumptions I made

- Mock auth is acceptable for this assignment
- A viewer can see top-level dashboard numbers, but not detailed records
- An analyst can read records and deeper dashboard insights, but cannot modify data
- User deletion is better represented as deactivation than a hard delete
- SQLite is enough here since the goal is backend structure and logic, not infra

## Things I would improve next

If I had a little more time, I’d probably add:

- proper JWT authentication
- automated tests around the role matrix and summary calculations
- migrations instead of relying on `create_all`
- better audit history for updates/deletes
- maybe separate policy objects if the authorization rules grew more complex

## Quick note

I tried to keep the code readable first. It’s not meant to be “enterprise” or overly clever. The idea was to make something.
