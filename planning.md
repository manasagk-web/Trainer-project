# Trainer Management Platform – Project Plan

## 1. Project Overview & Core Constraints

This document outlines the architecture, database design, UI layout, and 10-phase development roadmap for the **Trainer Management Platform** based on [instruction.txt](./instruction.txt).

### Architectural Principles
- **Server-Side Rendering (SSR) Only:** Traditional Flask architecture rendering HTML via **Jinja2** templates.
- **No Frontend Frameworks:** Frontend frameworks such as **React, Angular, and Vue are explicitly prohibited**. Interactivity is handled using **Bootstrap 5** components and **Vanilla JavaScript** (`fetch` API where lightweight async updates are needed, progressive enhancement, and **Chart.js** for visualizations).
- **Modular Blueprint Structure:** Use **Flask Blueprints** and the Flask Application Factory pattern from Phase 1 so each functional domain remains decoupled and easy to maintain as the application grows.

---

## 2. Technology Stack

| Layer | Technology | Role / Notes |
| --- | --- | --- |
| **Backend** | Python + Flask | Core web server, routing, and Blueprint organization |
| **Frontend Markup & Styling** | HTML5 + CSS3 | Semantic structure and custom theme styles |
| **UI Framework** | Bootstrap 5 | Responsive grid, sidebar, tables, modals, cards, alerts |
| **Templates** | Jinja2 | Server-rendered templates with base layouts and reusable macros/partials |
| **Database** | MySQL | Relational data store |
| **ORM** | Flask-SQLAlchemy | Models, relationships, queries (paired with Flask-Migrate/Alembic for schema migrations and a MySQL driver such as `PyMySQL`) |
| **Authentication** | Flask-Login | Session management, `@login_required`, current user context |
| **Form Validation** | Flask-WTF | CSRF protection, server-side form definitions, and validation |
| **Charts** | Chart.js | Dashboard & analytics charts (utilization, attendance trends, ratings) |
| **Icons** | Bootstrap Icons | Consistent UI iconography across sidebar, buttons, and KPI cards |
| **Client-Side Scripting** | Vanilla JavaScript | Dynamic filtering, confirmation dialogs, AJAX/Fetch helpers, Chart.js initialization |

---

## 3. Proposed Project Structure

```text
trainer-platform/
├── app/
│   ├── __init__.py              # Application factory (create_app), extension init, blueprint registration
│   ├── config.py                # Dev / Test / Prod configurations (MySQL URI, CSRF, session settings)
│   ├── extensions.py            # Shared instances: db, login_manager, csrf, migrate
│   ├── models/                  # SQLAlchemy models grouped by domain
│   │   ├── __init__.py
│   │   ├── user.py              # User accounts & roles
│   │   ├── trainer.py           # Trainer profiles, skills, availability
│   │   ├── program.py           # Training programs & batches
│   │   ├── schedule.py          # Trainer assignments & session schedules
│   │   ├── attendance.py        # Session attendance logs
│   │   ├── performance.py       # Feedback & performance evaluations
│   │   └── notification.py      # In-app notifications
│   ├── decorators.py            # Role-based access control decorators (e.g., @role_required)
│   ├── blueprints/
│   │   ├── auth/                # Login, logout, password management
│   │   ├── dashboard/           # Admin & role-specific overview dashboards
│   │   ├── trainers/            # Trainer CRUD, profiles, status
│   │   ├── programs/            # Training programs & batch management
│   │   ├── scheduling/          # Trainer assignment, conflict checks, calendar/schedule views
│   │   ├── attendance/          # Daily/session attendance marking & history
│   │   ├── performance/         # Trainer ratings, feedback forms, review summaries
│   │   └── reports/             # Analytics dashboards, CSV/PDF exports, notifications
│   ├── templates/
│   │   ├── base.html            # Authenticated layout (sidebar + topbar + flash messages)
│   │   ├── base_auth.html       # Clean layout for login/auth pages
│   │   ├── components/          # Reusable Jinja partials (sidebar, navbar, pagination, alerts)
│   │   └── <module>/            # Templates per blueprint
│   └── static/
│       ├── css/
│       │   └── main.css         # Custom theme variables, sidebar transitions, card styles
│       ├── js/
│       │   ├── main.js          # Sidebar toggle, confirmation modals, toast helpers
│       │   └── charts.js        # Chart.js setup helpers
│       └── img/                 # Logos, default avatars
├── migrations/                  # Flask-Migrate database migration scripts
├── tests/                       # Pytest test suite (auth, CRUD, scheduling, attendance, RBAC)
├── .env.example                 # Environment variable template (DB_URL, SECRET_KEY)
├── requirements.txt             # Pinned Python dependencies
└── run.py                       # Application entry point
```

---

## 4. Database Schema Plan (MySQL)

Core relational entities to implement via Flask-SQLAlchemy:

1. **`users`**
   - `id` (PK), `full_name`, `email` (unique), `password_hash`, `role` (`admin`, `manager`, `trainer`), `is_active`, `created_at`, `updated_at`
2. **`trainers`**
   - `id` (PK), `user_id` (FK -> `users.id`, nullable if profile created before portal activation), `employee_code` (unique), `phone`, `specialization`, `certifications`, `experience_years`, `hourly_rate` / `employment_type` (`full_time`, `contract`), `status` (`active`, `inactive`, `on_leave`), `bio`, `created_at`
3. **`training_programs`**
   - `id` (PK), `code` (unique), `title`, `category`, `description`, `duration_hours`, `level` (`beginner`, `intermediate`, `advanced`), `is_active`, `created_at`
4. **`batches`**
   - `id` (PK), `program_id` (FK -> `training_programs.id`), `batch_code` (unique), `name`, `start_date`, `end_date`, `capacity`, `mode` (`in_person`, `virtual`, `hybrid`), `location_or_link`, `status` (`planned`, `ongoing`, `completed`, `cancelled`)
5. **`trainer_assignments`** (Schedules & Assignments)
   - `id` (PK), `trainer_id` (FK -> `trainers.id`), `batch_id` (FK -> `batches.id`), `session_title`, `session_date`, `start_time`, `end_time`, `role_in_batch` (`lead`, `assistant`), `status` (`scheduled`, `completed`, `cancelled`), `notes`
6. **`attendance_records`**
   - `id` (PK), `assignment_id` (FK -> `trainer_assignments.id`), `trainer_id` (FK -> `trainers.id`), `date`, `check_in_time`, `check_out_time`, `status` (`present`, `absent`, `late`, `excused`), `remarks`, `marked_by` (FK -> `users.id`), `marked_at`
7. **`performance_reviews`**
   - `id` (PK), `trainer_id` (FK -> `trainers.id`), `batch_id` (FK -> `batches.id`, nullable), `reviewer_id` (FK -> `users.id`), `rating` (1–5), `punctuality_score`, `delivery_score`, `engagement_score`, `feedback_comments`, `review_date`
8. **`notifications`**
   - `id` (PK), `user_id` (FK -> `users.id`), `title`, `message`, `category` (`schedule`, `attendance`, `performance`, `system`), `is_read`, `link_url`, `created_at`

---

## 5. Role-Based Access Control (RBAC)

| Role | Primary Capabilities |
| --- | --- |
| **Admin** | Full system access: manage users & roles, CRUD trainers, programs, batches, assignments, override attendance, view all analytics & reports |
| **Manager / Coordinator** | Manage programs, batches, trainer assignments, attendance tracking, performance reviews, and team training analytics |
| **Trainer** | View personal dashboard, assigned batches & schedule, own attendance history, received feedback/ratings, and personal notifications |

---

## 6. UI/UX & Application Design Direction

Drawing from the design references in [instruction.txt](./instruction.txt):
- **Layout Pattern:** Clean modern admin panel inspired by fitness/training management dashboards—persistent collapsible left sidebar with **Bootstrap Icons**, top utility bar (search/user profile/notifications bell with unread badge), and a structured content area.
- **Dashboard Aesthetics:** High-clarity KPI summary cards (Active Trainers, Ongoing Batches, Today's Sessions, Attendance Rate, Average Rating), paired with **Chart.js** visualizations (bar/line charts for session volume & attendance, doughnut chart for trainer utilization) and compact action tables.
- **Analytics Focus:** Manager-friendly training analytics views highlighting team capacity, batch completion status, and trainer performance trends.
- **Future Extensibility (Microsoft 365):** Keep authentication (`auth` blueprint) and scheduling (`scheduling` blueprint) cleanly abstracted so optional future integrations—such as Microsoft Entra ID SSO, Outlook calendar sync, or Microsoft Teams meeting links—can be plugged in without refactoring core models.

---

## 7. Phased Development Roadmap

### Phase 1: Project Setup, Flask Configuration, and MySQL Connection
- **Goals:** Establish repository structure, dependency management, environment config, and verified MySQL connectivity.
- **Tasks:**
  - Create Python virtual environment and `requirements.txt` (`Flask`, `Flask-SQLAlchemy`, `Flask-Migrate`, `Flask-Login`, `Flask-WTF`, `PyMySQL`, `python-dotenv`, `email-validator`, `pytest`).
  - Implement `app/config.py` (loading `SECRET_KEY`, `SQLALCHEMY_DATABASE_URI`, etc. from `.env`).
  - Initialize `app/__init__.py` (`create_app`), `app/extensions.py`, and initial Blueprint stubs.
  - Configure MySQL database, initialize `Flask-Migrate`, and verify DB connection/health route.
- **Exit Criteria:** App boots cleanly, connects to MySQL, and applies initial migration without errors.

### Phase 2: Login, Logout, and Role-Based Authentication
- **Goals:** Secure the platform with session-based login and role enforcement.
- **Tasks:**
  - Build `User` model (`werkzeug.security` password hashing, `UserMixin`) and seed script/CLI command for an initial Admin account.
  - Implement `auth` blueprint (`login`, `logout`, `change_password`) with `Flask-WTF` forms and CSRF protection.
  - Configure `Flask-Login` (`login_manager.user_loader`, `login_view`, session protection).
  - Create `@role_required(...)` decorator in `app/decorators.py` and custom `403` / `404` error pages.
  - Build clean Bootstrap 5 login template (`templates/auth/login.html`).
- **Exit Criteria:** Users can log in/out, passwords are hashed, unauthenticated users are redirected, and role-restricted routes return `403` for unauthorized roles.

### Phase 3: Admin Dashboard and Sidebar Layout
- **Goals:** Build the reusable master shell and landing dashboards.
- **Tasks:**
  - Create `templates/base.html` featuring a responsive Bootstrap 5 sidebar, top navbar (user menu, notification indicator), flash message container, and mobile drawer toggle in Vanilla JS.
  - Create `static/css/main.css` for consistent spacing, card shadows, status badges, and active nav highlighting.
  - Build `dashboard` blueprint with KPI summary cards (initially backed by live DB counts) and placeholder/live Chart.js widgets.
  - Provide role-aware dashboard views (Admin/Manager overview vs. Trainer personal overview).
- **Exit Criteria:** Authenticated users see a responsive sidebar layout and live summary metrics tailored to their role.

### Phase 4: Trainer Management (CRUD)
- **Goals:** Full lifecycle management of trainer profiles.
- **Tasks:**
  - Implement `Trainer` model and `trainers` blueprint (`list`, `create`, `detail`, `edit`, `toggle_status`/`delete`).
  - Build `TrainerForm` using `Flask-WTF` (validating email, phone, employee code uniqueness, specialization, status).
  - Add server-side search, status/specialization filtering, and pagination on the trainer directory page.
  - Build trainer detail view showing profile info, assigned batches, attendance summary, and review history tabs.
- **Exit Criteria:** Admins/Managers can create, search, filter, view, edit, and deactivate/archive trainers with full form validation.

### Phase 5: Training Programs and Batch Management
- **Goals:** Manage training catalog and scheduled cohorts/batches.
- **Tasks:**
  - Implement `TrainingProgram` and `Batch` models with foreign key relationships and date/capacity constraints.
  - Build `programs` blueprint with CRUD routes for both programs and batches.
  - Validate batch dates (`end_date >= start_date`), positive capacity, and delivery mode (`in_person`, `virtual`, `hybrid`).
  - Build program catalog view and batch management views showing enrollment/capacity and status badges (`planned`, `ongoing`, `completed`, `cancelled`).
- **Exit Criteria:** Programs and batches can be created, updated, filtered by status/program, and viewed in detail.

### Phase 6: Trainer Assignment and Scheduling
- **Goals:** Assign trainers to batches/sessions and prevent scheduling conflicts.
- **Tasks:**
  - Implement `TrainerAssignment` model and `scheduling` blueprint.
  - Build assignment creation/editing forms selecting trainer, batch, date, start/end times, and role (`lead`/`assistant`).
  - Implement **conflict detection** logic preventing double-booking a trainer across overlapping time slots on the same date.
  - Build weekly/list schedule views with filters by trainer, batch, and date range, plus a "My Schedule" view for trainers.
- **Exit Criteria:** Trainers can be assigned to batch sessions, overlapping bookings are blocked with clear validation feedback, and schedules are viewable by date/trainer/batch.

### Phase 7: Attendance Management
- **Goals:** Track and audit trainer session attendance.
- **Tasks:**
  - Implement `AttendanceRecord` model and `attendance` blueprint.
  - Build daily/session attendance marking screen where Admin/Manager can mark `present`, `absent`, `late`, or `excused` with check-in/check-out times and remarks.
  - Add bulk/quick-mark actions for a given date's scheduled sessions using clean HTML forms / Vanilla JS helpers.
  - Build attendance history log with date-range and trainer filters plus summary attendance percentages.
- **Exit Criteria:** Attendance can be recorded against scheduled sessions, duplicate entries for the same session/trainer are prevented, and attendance rates update accurately.

### Phase 8: Performance and Feedback Management
- **Goals:** Capture structured evaluations and qualitative feedback for trainers.
- **Tasks:**
  - Implement `PerformanceReview` model and `performance` blueprint.
  - Create evaluation forms (`Flask-WTF`) with validated 1–5 ratings (overall, punctuality, delivery, engagement) and written feedback linked to a trainer and optional batch.
  - Display aggregated rating averages and individual review cards on both the Performance module and the Trainer profile page.
  - Allow trainers to view their own feedback summaries while restricting editing/deletion to Admins/Managers.
- **Exit Criteria:** Reviews can be submitted, validated, listed, and aggregated into average trainer scores.

### Phase 9: Reports, Analytics, and Notifications
- **Goals:** Provide actionable management insights, exports, and timely alerts.
- **Tasks:**
  - Build `reports` blueprint with interactive **Chart.js** visualizations:
    - Monthly session & attendance trends (line/bar chart).
    - Trainer workload / utilization distribution.
    - Top-rated trainers & program completion breakdown.
  - Implement CSV export endpoints for Trainer Directory, Attendance Logs, and Performance Summaries.
  - Implement `Notification` model and helper service triggered automatically on key events (e.g., new trainer assignment, schedule change/cancellation, new performance review).
  - Add topbar notification dropdown and "Mark as read" Vanilla JS endpoint.
- **Exit Criteria:** Managers/Admins can inspect interactive Chart.js analytics, export filtered CSV reports, and users receive in-app notifications for relevant updates.

### Phase 10: Testing, Security, and Deployment
- **Goals:** Harden the application, verify correctness, and prepare for production deployment.
- **Tasks:**
  - **Automated Testing (`pytest`):**
    - Unit tests for models, conflict detection, and rating calculations.
    - Integration tests for auth, RBAC enforcement, CRUD flows, attendance, and CSV exports using a dedicated test database config.
  - **Security Hardening:**
    - Verify CSRF protection is enabled on all POST/PUT/DELETE forms and fetch calls.
    - Enforce secure cookie flags (`SESSION_COOKIE_HTTPONLY`, `SESSION_COOKIE_SAMESITE`, `SESSION_COOKIE_SECURE` in production), strict SQLAlchemy parameterization, and input sanitization.
    - Remove debug mode (`DEBUG=False`), configure structured logging, and verify environment-based secrets.
  - **Deployment Readiness:**
    - Configure production WSGI server (e.g., Gunicorn on Linux or Waitress on Windows) and reverse proxy notes (Nginx/IIS).
    - Document database backup/migration procedures (`flask db upgrade`) and environment setup in `README.md`.
- **Exit Criteria:** All test suites pass, security checklist items are verified, and the app runs cleanly under a production WSGI server.

---

## 8. Immediate Next Step

Start **Phase 1** by creating the Flask project skeleton (`app/`, `requirements.txt`, `.env.example`, `run.py`), configuring the MySQL connection with `Flask-SQLAlchemy` and `Flask-Migrate`, and verifying the application factory boots cleanly.
