# ⚡ ChargeSpot

Smart EV Charging Station Locator and Booking System.

## Project Overview

ChargeSpot is a web-based application designed to help electric vehicle drivers locate charging stations, reserve chargers, manage charging sessions, and complete simulated payments.

The system also provides administrators with a dedicated dashboard to manage charging stations, chargers, user accounts, and usage reports.

ChargeSpot was developed as an academic project for the Software Engineering I course.

## Live Demo

The deployed ChargeSpot system is available at:

https://chargespotksa.pythonanywhere.com/login

The application is hosted on PythonAnywhere.

Administrator credentials are provided privately for academic evaluation.

## System Features

### Driver Features

- Account registration and authentication.
- Profile management.
- Vehicle management.
- Charging station search and filtering.
- Charger availability and details.
- Charger reservation.
- Reservation modification and cancellation.
- Reservation check-in.
- Charging session management.
- Simulated energy consumption.
- Automatic charging cost calculation.
- Simulated payments.
- Payment confirmation.
- Preferred payment method management.
- Reservation history.
- Charging and payment history.

### Administrator Features

- Administrator dashboard.
- System statistics.
- Charging station management.
- Station activation and deactivation.
- Charger management.
- Charger status management.
- User account management.
- Account activation and deactivation.
- Daily, weekly, and monthly usage reports.
- Reservation reports.
- Charging session reports.
- Revenue reports.

## Technologies

- Python 3.13
- Flask
- SQLite
- HTML5
- CSS3
- JavaScript
- Jinja2
- Flask-WTF
- python-dotenv
- Werkzeug
- Git and GitHub
- PythonAnywhere

## Project Structure

The main project files and directories are organized as follows:

```text
ChargeSpot/
├── routes/
│   ├── __init__.py
│   ├── auth.py
│   ├── driver.py
│   ├── reservations.py
│   └── payment_history.py
├── templates/
├── static/
│   ├── images/
│   └── style.css
├── tests/
│   └── test_student3_reservation_flow.py
├── docs/
├── app.py
├── database.py
├── schema.sql
├── seed.py
├── time_utils.py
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
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

Create a `.env` file in the project root:

```env
SECRET_KEY=your_generated_secret_key
PRODUCTION=0
```

Replace the placeholder with your generated key.

Never share or commit the `.env` file.

### 5. Initialize the database

```powershell
.\.venv\Scripts\python.exe database.py
```

### 6. Insert sample data

Configure any required local account environment variables according to `seed.py`, then run:

```powershell
.\.venv\Scripts\python.exe seed.py
```

### 7. Run the application

```powershell
.\.venv\Scripts\python.exe app.py
```

Open the following URL in your browser:

http://127.0.0.1:5000/login

## User Accounts and Access Control

ChargeSpot supports two user roles:

### Driver

Drivers can create their own accounts through the registration page and access the driver dashboard.

### Administrator

Administrator accounts are created in advance.

Public registration does not allow users to create administrator accounts.

Both roles use the same login page. After successful authentication, the system redirects each user to the appropriate dashboard according to their assigned role.

Administrator credentials for the deployed application are shared privately for academic evaluation.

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

The database structure and relationships are defined in `schema.sql`.

Foreign key enforcement is enabled to maintain referential integrity.

Each team member can initialize a separate local database using the provided database and seed scripts.

## Main Application Routes

| Route | Method | Purpose |
|---|---|---|
| `/` | GET | Redirect to login |
| `/register` | GET, POST | Driver registration |
| `/login` | GET, POST | User authentication |
| `/logout` | POST | User logout |
| `/driver` | GET | Driver dashboard |
| `/admin` | GET | Administrator dashboard |
| `/reservations/` | GET | View reservations |
| `/reservations/new` | GET, POST | Create a reservation |
| `/driver/payment/<session_id>` | GET, POST | Complete a simulated payment |
| `/driver/payment-method` | GET, POST | Manage preferred payment method |
| `/driver/reservation-history` | GET | View reservation history |
| `/driver/charging-history` | GET | View charging and payment history |
| `/admin/stations` | GET, POST | Manage charging stations |
| `/admin/chargers` | GET, POST | Manage chargers |
| `/admin/users` | GET | Manage user accounts |
| `/admin/reports` | GET, POST | View and generate reports |

## Security Features

The application implements several security measures:

- Password hashing using Werkzeug.
- Role-based access control.
- Protected driver and administrator routes.
- Session-based authentication.
- CSRF protection.
- Server-side input validation.
- Parameterized SQL queries.
- User account status verification.
- Record ownership verification.
- Environment-based configuration.
- Secure session cookie configuration for production.
- HTTPS access through PythonAnywhere.

Sensitive configuration files and local database files are excluded from version control.

## Testing

The system was tested through manual functional testing, integration testing, and automated regression testing.

Testing covered:

- Registration and authentication.
- Role-based authorization.
- Vehicle management.
- Charging station search.
- Reservation creation, modification, and cancellation.
- Overlapping reservation prevention.
- Reservation ownership verification.
- Reservation expiration.
- Charging session management.
- Energy consumption and cost calculation.
- Simulated payment processing.
- Administrator management functions.
- Reports and system statistics.

Automated reservation flow tests can be executed using:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_student3_reservation_flow.py" -v
```

## Deployment

The first release of ChargeSpot is deployed on PythonAnywhere.

The deployment uses:

- Flask application with WSGI configuration.
- SQLite database.
- Environment variables for sensitive configuration.
- HTTPS access.
- Production session cookie settings.
- Riyadh timezone for application timestamps.

The deployed application can be accessed without installing the project locally.

## GitHub Collaboration

Git and GitHub were used for version control and team collaboration throughout the development process.

Team members developed their assigned features, integrated changes, resolved conflicts, and tested the combined application.

## Current Project Status

**First Release – Phase 3 Completed**

- Project foundation and authentication implemented.
- Driver services implemented.
- Reservation and charging workflows implemented.
- Simulated payment services implemented.
- Administrator dashboard and management features implemented.
- Usage reports implemented.
- System integration and testing completed.
- Application deployed on PythonAnywhere.

ChargeSpot is an academic prototype. Charging activity and payment transactions are simulated for demonstration purposes.

## Academic Project

**Course:** Software Engineering I

**Department:** Computer Science

**College:** College of Computer and Information Sciences

**University:** Imam Mohammad Ibn Saud Islamic University

**Academic Year:** 2026–2027
