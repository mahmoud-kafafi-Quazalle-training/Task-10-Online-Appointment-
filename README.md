# Online Appointment Booking System

The User, Authentication, Service, Availability, and Booking modules use FastAPI,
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

Open `/docs` for the API. Migration `0001_users` creates the users table;
`0002_services` creates the services table and its provider foreign key;
`0003_availabilities` creates provider time slots and a PostgreSQL exclusion
constraint that prevents overlapping slots, including simultaneous requests.
`0004_bookings` creates bookings and a PostgreSQL partial unique index that
permits only one Pending or Confirmed booking per slot.
Do not create tables with `Base.metadata.create_all()` in a migrated database.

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

## Service API

| Method | Path | Access | Purpose |
| --- | --- | --- | --- |
| GET | `/providers` | Public | List active Providers (`limit`, `offset`); return `id` and `full_name` only |
| GET | `/services` | Public | List visible services with `name`, `provider_id`, `min_price`, `max_price`, `limit`, and `offset` filters |
| GET | `/services/{service_id}` | Public | Read one visible service |
| POST | `/services` | Active Provider | Create an active service owned by the signed-in Provider |
| GET | `/services/me` | Active Provider | List own services, including inactive ones |
| PATCH | `/services/{service_id}` | Owning active Provider | Change service details or `is_active` |
| DELETE | `/services/{service_id}` | Owning active Provider | Delete the service |

The public list and detail endpoints show only active services belonging to
active accounts that still have the Provider role. Lists are ordered by ID.
`limit` defaults to 10 and is capped at 100; `offset` defaults to 0. Prices use
decimal values with two fractional digits and durations are positive whole
minutes. `provider_id`, `id`, and `created_at` come from the server and cannot
be submitted in create or update requests. An empty update is rejected.

Example create body for `POST /services`:

```json
{
  "name": "Dental Checkup",
  "description": "Routine visit",
  "price": "75.50",
  "duration": 30
}
```

Use `GET /services?name=dental&min_price=50&max_price=100&limit=10&offset=0`
to search. Use `PATCH /services/1` with `{"is_active":false}` to hide a service
while keeping its record; use `{"is_active":true}` to show it again. `DELETE`
permanently removes a service that has no related records. When bookings are
added, their foreign key to services should use `RESTRICT`, without cascade
deletion. A service with bookings must stay available as a historical record;
delete should return 409 and the Provider can deactivate it instead.

To try the roles in Swagger `/docs`:

1. Register three Customer accounts using `POST /users`: Provider A, Provider B, and Customer. Use distinct emails.
2. With a trusted development Admin account, change A and B to `Provider` via `PATCH /api/admin/users/{user_id}`. Do not change the Customer role.
3. Click **Authorize** and log in as A. Create a service with the JSON above, save its returned ID, then call `GET /services/me`. Disable it with `PATCH`; `/services/me` still lists it while public `GET /services` does not.
4. Log out of Swagger and **Authorize** as B. `PATCH` and `DELETE` on A's service return 403. B can create and manage only B's own services.
5. Log out and **Authorize** as Customer. `GET /providers` and visible `GET /services` work, while `POST /services`, `GET /services/me`, `PATCH`, and `DELETE` return 403.

Run the test suite with `.venv\Scripts\python.exe -m pytest -q`. Most tests use
an in-memory SQLite database. To run the PostgreSQL concurrency tests, first
apply migrations to a disposable PostgreSQL database whose name ends in
`_test`, then set `APPOINTMENTS_TEST_DATABASE_URL` to its connection URL and
run the same Pytest command. These tests create temporary users and slots.
The development app and Alembic always use PostgreSQL.

## Availability API

| Method | Path | Access | Purpose |
| --- | --- | --- | --- |
| POST | `/availabilities` | Active Provider | Create a slot for the signed-in Provider |
| GET | `/availabilities/me` | Active Provider | List own slots, including unavailable ones |
| GET | `/availabilities?provider_id=2&date=2027-01-15` | Public | Browse future available slots for an active Provider |
| PATCH | `/availabilities/{availability_id}` | Owning active Provider | Change times or availability |
| DELETE | `/availabilities/{availability_id}` | Owning active Provider | Delete a slot without bookings |

Create with `{"start_time":"2027-01-15T09:00:00+02:00","end_time":"2027-01-15T10:00:00+02:00"}`.
Times must have a timezone, start in the future, and end after start. The
`date` filter means a UTC calendar date. Results are ordered by start time and
ID, with `limit` (1 to 100, default 10) and `offset` (default 0). Adjacent
slots are allowed; overlapping slots for the same Provider return 409.
The Provider identity always comes from the access token. Sign in through
Swagger **Authorize** with a Provider account before creating or changing
slots. Customer and Admin accounts cannot manage Provider slots.

## Booking API

| Method | Path | Access | Purpose |
| --- | --- | --- | --- |
| POST | `/bookings` | Active Customer | Request an appointment |
| GET | `/bookings/me` | Active Customer | List own bookings |
| GET | `/bookings/provider` | Active Provider | List bookings for own services |
| GET | `/bookings/{booking_id}` | Booking Customer or Provider | Read one permitted booking |
| POST | `/bookings/{booking_id}/cancel` | Owning Customer | Cancel a future Pending or Confirmed booking |
| POST | `/bookings/{booking_id}/approve` | Owning Provider | Confirm a future Pending booking |
| POST | `/bookings/{booking_id}/reject` | Owning Provider | Reject a Pending booking |
| POST | `/bookings/{booking_id}/complete` | Owning Provider | Complete a Confirmed booking after the slot ends |
| GET | `/api/admin/bookings` | Active Admin | List all bookings |
| GET | `/api/admin/bookings/{booking_id}` | Active Admin | Read any booking |

After signing in as a Customer, send
`{"service_id":1,"availability_id":2}` to `POST /bookings`. The response has
`Pending` status and immediately reserves the slot. Sign in as the service's
Provider using Swagger **Authorize** to view `GET /bookings/provider` and
approve or reject the request. A Customer can see and cancel only their own
bookings. Admins can browse all bookings with `limit` and `offset`; public
registration cannot create an Admin account. Lists are ordered by booking ID.

The service must be active and belong to the active Provider who owns the
future slot. A slot must last at least the service's duration in minutes.
These rules allow a longer slot for one appointment; each slot holds at most
one active booking. Rejection or cancellation makes a future slot available
again. Booking history remains, so slots and services with bookings cannot be
deleted; deactivate a service instead. Pending and Confirmed bookings also
prevent slot changes. PostgreSQL row locking and a partial unique index guard
simultaneous booking requests.

Allowed transitions are Pending to Confirmed or Rejected by the Provider;
Pending or Confirmed to Cancelled by the Customer while the slot is future;
and Confirmed to Completed by the Provider after the slot ends. Admins read
bookings but do not change their status.

## Postman collection

Import `postman/Online Appointment Booking System.postman_collection.json` and
`postman/Online Appointment Booking System.postman_environment.json` into
Postman, then select **Online Appointment Booking System - Local Test**. Point
`base_url` at a running instance backed by an isolated development database.
Set `admin_email` and `admin_password` in your local Postman environment for
an Admin account provisioned through a trusted setup process. The versioned
environment leaves these values empty; do not export populated credentials.

Run the whole collection in folder order with Collection Runner. Its first
request creates unique test emails and a temporary test password, and later
requests capture user IDs, service ID, and access tokens from responses. The
Admin requests promote the two newly registered test accounts to Provider.
The run checks registration, login, refresh, profile, Admin permissions,
service search, ownership, deactivation, reactivation, deletion, Provider
slot management, and the Booking lifecycle. Use a disposable database because
the run creates users and changes their roles.
