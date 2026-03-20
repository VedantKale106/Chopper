# MediCore HMS — Hospital Management System

A full-featured Hospital Management System built with Flask, SQLite, and Tailwind CSS.

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Seed the database (creates DB + sample data)
python database/seed.py

# 3. Run the application
python app.py
```

Open your browser at: **http://127.0.0.1:5000**

## Demo Credentials

| Role          | Username     | Password    |
|---------------|--------------|-------------|
| Admin         | admin        | admin123    |
| Doctor        | dr.smith     | doctor123   |
| Receptionist  | reception1   | recep123    |
| Nurse         | nurse1       | nurse123    |

## Modules

- **Auth / RBAC** — Login, role-based route protection
- **Patients** — Register, search, view profile, edit (Admin/Receptionist)
- **Doctors** — Add doctor accounts, manage profiles (Admin)
- **Appointments** — Book, track status (Scheduled/Completed/Cancelled)
- **Billing** — Create bills, add service line items, record payments, print receipts

## Project Structure

```
app.py              # Entrypoint
config.py           # Configuration
requirements.txt
database/
  models.py         # SQLAlchemy ORM models
  seed.py           # Seed sample data
  hms.db            # SQLite database (auto-created)
blueprints/
  auth/             # Login / logout / role decorators
  dashboard/        # Stats dashboard
  patients/         # Patient CRUD
  doctors/          # Doctor CRUD
  appointments/     # Appointment booking
  billing/          # Bills + payments
templates/          # Jinja2 HTML templates (Tailwind CSS)
```

## Tech Stack
- **Backend**: Python 3.10+, Flask 3.x, SQLAlchemy, Flask-Login
- **Frontend**: Tailwind CSS (CDN), Font Awesome icons, Vanilla JS
- **Database**: SQLite
