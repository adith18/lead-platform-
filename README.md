# Lead Platform

A lead management application for a small sales team: a public capture form feeds
leads into a pipeline that admins and members can triage, assign, and work through,
with a full activity trail for accountability.

**Stack:** Django + Django REST Framework (backend/API) · PostgreSQL · React + Vite (frontend) · JWT auth

---

## Live demo

- **App:** https://lead-platform-orpin.vercel.app
- **API:** https://lead-platform-api-k797.onrender.com/api
- **Django admin:** https://lead-platform-api-k797.onrender.com/admin/

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `Admin!2345` |
| Member | `member` | `Member!2345` |

> Note: the backend is on Render's free tier, which spins down after 15 minutes
> of inactivity. The first request after idle can take up to ~50 seconds to
> respond while it wakes back up — this is a free-tier tradeoff, not a bug.

---

## 1. Architecture & data model

```
┌─────────────────┐        ┌──────────────────────┐        ┌──────────────┐
│  Public visitor  │──POST─▶│  /api/public/leads/  │──────▶│              │
└─────────────────┘        └──────────────────────┘        │              │
                                                             │  PostgreSQL  │
┌─────────────────┐   JWT   ┌──────────────────────┐        │              │
│ Admin / Member   │◀──────▶│   Django REST API     │◀─────▶│  (leads,     │
│ (React SPA)      │        │  (roles + audit log)  │        │   users,     │
└─────────────────┘        └──────────────────────┘        │   notes,     │
                                                             │   activity)  │
                                                             └──────────────┘
```

- **Frontend** (`/client`) — React SPA. `/` is the public capture form (no auth).
  `/app` is the internal console (protected client-side *and* server-side).
- **Backend** (`/backend`) — Django + DRF exposes a JSON API. All authorization is
  enforced server-side; the frontend hiding a button is a UX nicety, never the
  security boundary.
- **Database** — PostgreSQL. Four tables, one clear responsibility each:

| Table | Purpose |
|---|---|
| `users` | Custom user model with a `role` (`ADMIN` / `MEMBER`) used for every permission check. |
| `leads` | The lead record itself: contact info, `status` (pipeline stage), `assigned_to`. |
| `notes` | Free-text notes on a lead, timestamped and attributed to an author. Append-only in practice (no edit/delete endpoint). |
| `activity_logs` | **Immutable, system-generated** audit trail. One row per meaningful event: `created`, `status_changed`, `assigned`, `note_added`. Never written to directly by a client — always inserted by the view logic alongside the state change it describes. |

Why a separate `activity_logs` table instead of relying on `notes` or `updated_at`:
notes are human commentary the sales team writes; the activity trail is a factual,
tamper-evident record of *what happened and when*, which is what "activity trail"
in the brief calls for — you can reconstruct a lead's entire history from it alone.

**Lead lifecycle (pipeline):** `NEW → CONTACTED → QUALIFIED → PROPOSAL → WON`, with
a parallel `LOST` state reachable from any stage.

---

## 2. Auth & permissions

Authentication is JWT (access + refresh) via `djangorestframework-simplejwt`.
Every request to a protected endpoint carries `Authorization: Bearer <access token>`.

| Rule | Admin | Member |
|---|---|---|
| View any lead, list/search/filter | ✅ | ✅ |
| Create a lead internally | ✅ | ✅ |
| Update status of a lead **assigned to them** | ✅ | ✅ |
| Update status of a lead **not** assigned to them | ✅ | ❌ (403) |
| Assign / reassign a lead to any user | ✅ | ❌ (400 — field rejected) |
| Add a note to a lead assigned to them | ✅ | ✅ |
| Add a note to a lead not assigned to them | ✅ | ❌ (403) |
| Delete a lead | ✅ | ❌ (403) |
| List all users (for the assignment dropdown) | ✅ | ❌ (403) |

This is enforced in two layers on the backend (`leads/permissions.py`,
`leads/serializers.py`) — object-level permission checks *and* serializer-level
field validation, so a member can never smuggle an `assigned_to_id` through even
on a field they're otherwise allowed to PATCH. The React app also hides
admin-only controls (the assignment dropdown, delete button) for members, but
that's purely cosmetic — every rule above is re-checked on the server regardless
of what the client sends.

---

## 3. API documentation

Base URL: `/api`. All authenticated endpoints require `Authorization: Bearer <token>`.
All responses are JSON. Errors are shaped as `{"error": "..."}`.

### Auth

| Method | Path | Auth | Description | Success | Errors |
|---|---|---|---|---|---|
| POST | `/auth/login/` | none | `{username, password}` → `{access, refresh, user}` | 200 | 401 invalid credentials |
| POST | `/auth/refresh/` | none | `{refresh}` → `{access}` | 200 | 401 expired/invalid refresh token |
| GET | `/me/` | required | Current user's profile | 200 | 401 |

### Public lead capture

| Method | Path | Auth | Description | Success | Errors |
|---|---|---|---|---|---|
| POST | `/public/leads/` | none | Capture a lead from the public form. Body: `name, email, phone?, company?, message?`. Status is always forced to `NEW`; `source` forced to `public_form`. Rate-limited (20/min/IP). | 201 | 400 validation (e.g. missing name/email), 429 rate-limited |

### Leads

| Method | Path | Auth | Description | Success | Errors |
|---|---|---|---|---|---|
| GET | `/leads/` | required | Paginated list. Query params below. | 200 | 401 |
| POST | `/leads/` | required | Create a lead internally (`source=internal`). | 201 | 400, 401 |
| GET | `/leads/{id}/` | required | Full detail incl. nested `notes` and `activities`. | 200 | 401, 404 |
| PATCH | `/leads/{id}/` | required | Update `status`, or (**admin only**) `assigned_to_id`. | 200 | 400 (member tried to reassign, or bad status value), 401, 403 (member editing a lead not theirs), 404 |
| DELETE | `/leads/{id}/` | **admin only** | Delete a lead. | 204 | 401, 403, 404 |
| GET | `/leads/{id}/notes/` | required | List notes on a lead. | 200 | 401, 404 |
| POST | `/leads/{id}/notes/` | required | Add a timestamped note. Member: only on leads assigned to them. | 201 | 400, 401, 403, 404 |
| GET | `/leads/{id}/activity/` | required | The lead's full audit trail, oldest first. | 200 | 401, 404 |

**List query params (`GET /leads/`):**

| Param | Type | Example |
|---|---|---|
| `page` | int | `?page=2` |
| `status` | enum | `?status=QUALIFIED` |
| `assigned_to` | uuid | `?assigned_to=<user-id>` |
| `unassigned` | bool | `?unassigned=true` |
| `created_after` / `created_before` | ISO datetime | `?created_after=2026-01-01T00:00:00Z` |
| `search` | string | `?search=acme` (matches name, email, company) |
| `ordering` | string | `?ordering=-created_at` (any of `created_at`, `updated_at`, `status`, `name`; prefix `-` to reverse) |

List responses are paginated (`PAGE_SIZE=10`):
```json
{ "count": 42, "next": "http://.../api/leads/?page=2", "previous": null, "results": [ ... ] }
```

### Users

| Method | Path | Auth | Description | Success | Errors |
|---|---|---|---|---|---|
| GET | `/users/` | **admin only** | List all users, for populating the assignment dropdown. | 200 | 401, 403 |

### Example: full lifecycle via curl

```bash
# 1. Public capture (no auth)
curl -X POST $API/public/leads/ -H "Content-Type: application/json" \
  -d '{"name":"Jane Doe","email":"jane@acme.com","company":"Acme"}'

# 2. Log in
curl -X POST $API/auth/login/ -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"Admin!2345"}'
# -> {"access": "...", "refresh": "...", "user": {...}}

# 3. Assign the lead (admin only)
curl -X PATCH $API/leads/<lead-id>/ -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"assigned_to_id":"<user-id>"}'

# 4. Move it through the pipeline (as the assignee)
curl -X PATCH $API/leads/<lead-id>/ -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"status":"CONTACTED"}'

# 5. Add a note
curl -X POST $API/leads/<lead-id>/notes/ -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"body":"Left a voicemail."}'
```

---

## 4. Local setup

Requires Python 3.11+, Node 18+. PostgreSQL is optional locally — omit
`DATABASE_URL` in `.env` to fall back to SQLite for local dev.

### Backend

```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # then edit values for local use, see note below
python manage.py migrate
python manage.py seed          # creates demo admin/member users + sample leads
python manage.py runserver
```

Recommended local `.env` values (different from the production `.env.example`
defaults, which assume Render):
```
DEBUG=True
SECRET_KEY=dev-only-secret-key-12345
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:5173
```
Leave `DATABASE_URL` commented out/omitted to use SQLite, or point it at a local
Postgres instance if you have one running.

### Frontend

```bash
cd client
cp .env.example .env           # VITE_API_URL=http://localhost:8000/api
npm install
npm run dev                    # http://localhost:5173
```

### Tests

```bash
cd backend
source venv/bin/activate
python manage.py test leads -v 2
```

15 tests covering: login success/failure, unauthenticated access rejected, admin-only
endpoints, member-can-edit-own / cannot-edit-others'-leads, member cannot reassign or
delete, admin can do both, the full public-capture → assign → status-change → note →
activity-trail flow, pagination, search, and 404 handling.

---

## 5. Deployment (free tier)

This project is deployed exactly this way — see [Live demo](#live-demo) above.
Postgres + backend on [Render](https://render.com) (a `render.yaml` blueprint is
included at `backend/render.yaml`), frontend as a static site on
[Vercel](https://vercel.com).

### Backend (Render)

1. Push this repo to GitHub.
2. In Render: **New → Blueprint**, connect the repo, and when asked for the
   blueprint file path enter `backend/render.yaml` (it lives inside `backend/`,
   not the repo root).
3. This provisions a free Postgres database and a free web service together and
   wires `DATABASE_URL` automatically. The web service's `rootDir` is set to
   `backend`, and its `buildCommand` runs `pip install`, `collectstatic`,
   `migrate`, and `seed` all in one step, since Render's free tier doesn't
   include interactive Shell access to run `seed` manually afterward. The seed
   command is idempotent (`get_or_create`), so it's safe to run on every deploy.
4. Once live, update the `CORS_ALLOWED_ORIGINS` env var to your frontend's actual
   Vercel URL (see step 4 under Frontend below).

### Frontend (Vercel)

1. **New Project → Import** this repo, set **Root Directory** to `client`.
2. Framework preset: Vite (auto-detected). Build command `npm run build`, output
   dir `dist`.
3. Add env var `VITE_API_URL` = `https://<your-render-service>.onrender.com/api`.
4. Deploy. Vercel gives you a stable production domain (visible on the project's
   **Overview** page under "Domains") — use that one for `CORS_ALLOWED_ORIGINS`
   on Render, not the longer per-deployment preview URL.

(Render's free web services spin down after 15 minutes of inactivity — the first
request after idle can take up to ~50s to respond. This is a known free-tier
tradeoff, not a bug.)

---

## 6. Demo credentials

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `Admin!2345` |
| Member | `member` | `Member!2345` |

Created by `python manage.py seed`. **Rotate these before using this for anything
beyond a demo/review.**

---

## 7. Project layout

```
lead-platform/
├── backend/            Django + DRF API
│   ├── config/          settings, root urls, wsgi
│   ├── leads/            models, views, serializers, permissions, filters, tests/
│   ├── render.yaml       Render deploy blueprint
│   └── requirements.txt
└── client/              React (Vite) frontend
    └── src/
        ├── pages/        PublicForm, Login, Dashboard, LeadDetail
        ├── components/   Layout, StatusPipeline, ProtectedRoute
        └── context/      AuthContext (JWT session state)
```
## 8. AI usage

I used AI tools mainly on the frontend — refining layout, spacing, and visual
polish beyond my first pass, and for wiring up some of the trickier integration
points between the React app and the Django API (auth token handling, the nested
notes/activity requests on the lead detail view). The data model, permission
logic, and tests were my own design; where AI-assisted code didn't match the
rest of the app's structure or introduced something I didn't want, I rewrote it
rather than keeping it as-is.