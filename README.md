# Trainer Management Platform (TrainerHub)

A server-rendered **Trainer Management Platform** built with **Python**, **Flask** (Blueprints + Application Factory), **Jinja2**, **HTML5/CSS3**, **Bootstrap 5**, **Bootstrap Icons**, **Chart.js**, **Vanilla JavaScript**, and **MySQL** (`Flask-SQLAlchemy`).

> No frontend SPA frameworks (React, Angular, Vue) are used.

---

## Features Implemented

- **Authentication & RBAC (`auth`)**: Session-based login/logout (`Flask-Login`), CSRF protection (`Flask-WTF`), password hashing, password change, and Admin user account management (`admin`, `manager`, `trainer` roles).
- **Role-Aware Dashboards (`dashboard`)**: Operations KPI cards, **Chart.js** visualizations, upcoming 7-day sessions, recent reviews, and a dedicated Trainer portal view.
- **Trainer Management (`trainers`)**: Full CRUD, search & status filtering, pagination, linked portal accounts, and detailed trainer profile views.
- **Training Programs & Batches (`programs`)**: Curriculum catalog, cohort/batch scheduling, capacity/enrollment validation, and delivery modes (`in_person`, `virtual`, `hybrid`).
- **Assignment & Scheduling (`scheduling`)**: Assign trainers to batch sessions with automatic **time-overlap conflict detection** and in-app notifications.
- **Attendance Management (`attendance`)**: Daily session attendance marking, detailed check-in/check-out entry, duplicate-proof upsert, filterable history, and personal attendance views.
- **Performance & Feedback (`performance`)**: Multi-criteria evaluations (overall, punctuality, delivery, engagement), comments, average rating computation, and trainer feedback portal.
- **Reports, Analytics & Notifications (`reports`)**: Interactive Chart.js dashboards, JSON analytics endpoint (`/reports/api/analytics`), CSV exports (trainers, attendance, performance), and notification inbox with mark-as-read support.

---

## Local Setup

1. **Create & activate a Python virtual environment** (Python 3.11+ recommended):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Configure MySQL & Environment Variables**:
   Create a MySQL database (e.g., `trainer_platform`):
   ```sql
   CREATE DATABASE trainer_platform CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
   Copy `.env.example` to `.env` and update `SECRET_KEY` and `DATABASE_URL`:
   ```env
   FLASK_ENV=development
   SECRET_KEY=replace-with-a-strong-random-secret
   DATABASE_URL=mysql+pymysql://root:password@localhost:3306/trainer_platform?charset=utf8mb4
   ```

3. **Initialize tables & seed demo data**:
   ```powershell
   $env:FLASK_APP = "run.py"
   flask db init       # first time only, if migrations/ does not exist yet
   flask db migrate -m "Initial schema"
   flask db upgrade
   flask seed-db
   ```
   *(Quick local alternative without Alembic migrations: `flask init-db` followed by `flask seed-db`.)*

4. **Run the development server**:
   ```powershell
   python run.py
   ```
   Open `http://127.0.0.1:5000`.

### Default Seeded Accounts
- **Admin:** `admin@trainerplatform.com` / `ChangeMe123!` *(or values from `ADMIN_EMAIL` / `ADMIN_PASSWORD`)*
- **Manager:** `manager@trainerplatform.com` / `Manager123!`
- **Trainer:** `alex.mercer@trainerplatform.com` / `Trainer123!`

---

## Running Tests

```powershell
pytest -v
```
By default, `TestingConfig` uses in-memory SQLite (`sqlite:///:memory:`). To run tests against a dedicated MySQL test database, set `TEST_DATABASE_URL` in your environment.

---

## Production Deployment Notes

- Set `FLASK_ENV=production`, a strong `SECRET_KEY`, and `DATABASE_URL` pointing to your production MySQL instance.
- Run behind a reverse proxy (Nginx / IIS) with HTTPS enabled so `SESSION_COOKIE_SECURE=True` works properly.
- Serve with a production WSGI server:
  - **Linux:** `gunicorn -w 4 -b 0.0.0.0:8000 run:app`
  - **Windows:** `waitress-serve --host=0.0.0.0 --port=8000 run:app`
