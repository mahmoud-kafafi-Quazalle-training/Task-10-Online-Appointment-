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
| POST | `/auth/login` | Public | Log in with form fields `username` and `password` |
| POST | `/auth/refresh` | Refresh token | Get a new access token |
| GET | `/api/admin/users` | Admin, active | List users (`limit`, `offset`) |
| GET | `/api/admin/users/{user_id}` | Admin, active | Read a user |
| PATCH | `/api/admin/users/{user_id}` | Admin, active | Change role or active status |

Registration accepts `full_name`, `email`, and `password` (at least 12
characters). It always creates a Customer. Profile updates reject role and
active status fields. Admin updates accept only `role` and `is_active`.
Responses never include password fields. Duplicate emails return HTTP 409.

## Login and token renewal

Set `JWT_SECRET_KEY` in your local `.env` to a random secret (generate one with
`py -c "import secrets; print(secrets.token_urlsafe(48))"`). Keep it private.
`JWT_ALGORITHM=HS256`, `ACCESS_TOKEN_MINUTES=15`, and `REFRESH_TOKEN_DAYS=7`
are the defaults in `.env.example`; the token lifetimes can be changed there.

The signup → login → current user flow is:

```powershell
# 1. Register a Customer. Public registration cannot choose Admin.
curl.exe -X POST http://localhost:8000/users -H "Content-Type: application/json" -d '{"full_name":"Example User","email":"user@example.org","password":"example passphrase"}'

# 2. Log in. The form field is called username, but its value is the email.
curl.exe -X POST http://localhost:8000/auth/login -d "username=user@example.org" -d "password=example passphrase"

# 3. Copy the returned access_token and use it for the profile.
curl.exe http://localhost:8000/users/me -H "Authorization: Bearer ACCESS_TOKEN"

# 4. Renew access with the returned refresh_token.
curl.exe -X POST http://localhost:8000/auth/refresh -H "Content-Type: application/json" -d '{"refresh_token":"REFRESH_TOKEN"}'
```

In `/docs`, use `POST /users` first. Click **Authorize**, enter the email in
**username** and the password in **password**, then click **Authorize** in the
dialog. Swagger obtains an access token from `/auth/login` and sends it with
protected requests. Login returns a 15-minute access token and a 7-day refresh
token with the default settings. Refresh returns a new access token; it does
not rotate the refresh token. A disabled account cannot log in, use an old
token, or refresh it.

To test Admin endpoints, use an Admin account already provisioned in your
development database through a trusted setup process. Public signup always
creates a Customer. Log in with that account in Swagger **Authorize** or send
its access token as `Authorization: Bearer ACCESS_TOKEN`. For example, call
`GET /api/admin/users?limit=10&offset=0`, then
`PATCH /api/admin/users/2` with `{"role":"Provider","is_active":false}`.
Customer tokens receive HTTP 403 on these endpoints.

Run the test suite with `.venv\Scripts\python.exe -m pytest -q`. Tests use an
in-memory SQLite database; the development app and Alembic use PostgreSQL.
