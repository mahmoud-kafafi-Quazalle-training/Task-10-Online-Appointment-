# Online Appointment Booking System

The User Management module is available on `feature/user`. It uses FastAPI,
SQLAlchemy 2.0, Pydantic v2, PostgreSQL, Alembic, and Argon2 password hashes.

## Local setup

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `DATABASE_URL` in `.env` to a development PostgreSQL URL, such as
`postgresql://user:password@localhost:5432/appointments`. Then run:

```powershell
.venv\Scripts\alembic.exe upgrade head
.venv\Scripts\uvicorn.exe app.main:app --reload
```

Open `/docs` for the API. The existing `0001_users` migration creates the
`users` table and its unique email constraint. Do not create the table again
with `Base.metadata.create_all()` in a migrated database.

## User API

| Method | Path | Access | Purpose |
| --- | --- | --- | --- |
| POST | `/users` | Public | Register a Customer |
| GET | `/users/me` | Signed in, active | Read own profile |
| PATCH | `/users/me` | Signed in, active | Update own name or email |
| GET | `/users` | Admin, active | List users (`limit`, `offset`) |
| GET | `/users/{user_id}` | Admin, active | Read a user |
| PATCH | `/users/{user_id}` | Admin, active | Change role or active status |

Registration accepts `full_name`, `email`, and `password` (at least 12
characters). It always creates a Customer. Profile updates reject role and
active status fields. Admin updates accept only `role` and `is_active`.
Responses never include password fields. Duplicate emails return HTTP 409.

Authentication is not part of this project yet. `get_current_user` in
`app/dependencies.py` currently returns HTTP 401 for protected routes. When
authentication is added, replace that dependency with one that validates the
credential and loads the User from the database. Do not accept a caller
supplied user ID or role as proof of identity. Provision the first Admin via a
trusted setup process; public registration cannot create one. The tests use a
dependency override only in their isolated test application.

Run the test suite with `.venv\Scripts\python.exe -m pytest -q`. Tests use an
in-memory SQLite database; the development app and Alembic use PostgreSQL.
