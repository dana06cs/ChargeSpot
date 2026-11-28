
# ChargeSpot

Smart EV Charging Station Locator and Booking System.

## Project Overview

ChargeSpot is a web application designed to help electric vehicle drivers locate charging stations, reserve chargers, manage charging sessions, and complete payments. Administrators can manage stations, chargers, users, and usage reports.

## Technologies

- Python 3.13
- Flask
- SQLite
- HTML
- CSS
- JavaScript
- Jinja2
- Flask-WTF
- python-dotenv
- Git and GitHub

## Project Structure

```text
ChargeSpot/
├── routes/
│   ├── __init__.py
│   └── auth.py
├── templates/
│   ├── register.html
│   ├── login.html
│   └── dashboard.html
├── static/
│   └── style.css
├── app.py
├── database.py
├── schema.sql
├── seed.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation and Setup (Windows)

### 1. Clone the repository

```bash
git clone https://github.com/dana06cs/ChargeSpot.git
cd ChargeSpot
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

### 3. Install the required packages

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Configure the secret key

Generate a unique secret key:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Create a `.env` file in the project root and add:

```env
SECRET_KEY=your_generated_secret_key
```

Replace the placeholder with your generated key.
Never share or commit this file.

### 5. Initialize the database

```powershell
.\.venv\Scripts\python.exe database.py
```

### 6. Insert sample data

```powershell
.\.venv\Scripts\python.exe seed.py
```

### 7. Run the application

```powershell
.\.venv\Scripts\python.exe app.py
```

Open the following URL in your browser:

http://127.0.0.1:5000/login

## Demo Accounts

These accounts are for local development and testing only.

### Administrator

- Email: admin@chargespot.com
- Password: Admin123!

### Driver

- Email: driver@chargespot.com
- Password: Driver123!

## Database

The application uses SQLite with the following tables:

- Users
- Vehicles
- ChargingStations
- Chargers
- Reservations
- ChargingSessions
- Payments
- UsageReports

The database structure is defined in `schema.sql`.

Each team member creates a local database using the
provided initialization and seed scripts.

## Current Routes

| Route | Method | Purpose |
|---|---|---|
| / | GET | Temporary home page |
| /register | GET, POST | User registration |
| /login | GET, POST | User authentication |
| /driver | GET | Temporary driver dashboard |
| /admin | GET | Temporary administrator dashboard |
| /logout | POST | User logout |

## Implemented Foundation Features

- User registration
- Email uniqueness validation
- Password validation and hashing
- User login and logout
- Session management
- Role-based authorization
- Disabled account verification
- CSRF protection
- Database initialization
- Sample users, vehicles, stations, and chargers

## Development Guidelines

- Use the existing database schema.
- Preserve existing table and column names.
- Use get_db_connection() from database.py.
- Create separate Blueprints for each feature.
- Store HTML files in templates/.
- Store CSS, JavaScript, and images in static/.
- Use the shared authentication decorators.
- Protect driver pages with role_required("Driver").
- Protect administrator pages with role_required("Administrator").
- Verify record ownership when accessing user-specific data.
- Include a CSRF token in every POST form.

```html
<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
```

- Use parameterized SQL queries.
- Coordinate changes to shared files with the team.
- Do not commit the local database, virtual environment, or secret key.
- Test each feature before merging changes.

## GitHub Collaboration

Each team member should work on a separate branch.

Suggested branches:

- foundation-auth
- driver-services
- reservation-charging
- admin-dashboard
- payment-history

Test changes before submitting a pull request.

## Project Status

The project foundation and authentication features
have been implemented and manually tested.

Driver services, reservations, charging sessions,
payments, administration, reports, and the final
user interface are under development.

The current dashboards are temporary placeholders
for integration with the remaining modules.

## Academic Project

Software Engineering I
Imam Mohammed Ibn Saud Islamic University
Computer Science Department
