from time_utils import now_riyadh
from routes.driver import driver
import os
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_wtf.csrf import CSRFProtect, CSRFError
from routes.auth import auth, role_required
from routes.reservations import reservations
from routes.payment_history import payment_history
from database import get_db_connection
from datetime import datetime

load_dotenv()

app = Flask(__name__)

app.secret_key = os.environ["SECRET_KEY"]

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("PRODUCTION") == "1"
)

csrf = CSRFProtect(app)
@app.errorhandler(CSRFError)
def handle_csrf_error(error):
    flash("Your form has expired. Please try again.", "error")
    return redirect(url_for("auth.login"))

app.register_blueprint(auth)
app.register_blueprint(driver)
app.register_blueprint(reservations)
app.register_blueprint(payment_history)

@app.route("/")
def home():
    return redirect(url_for("auth.login"))


@app.route("/driver")
@role_required("Driver")
def driver_dashboard():
    return render_template("dashboard.html", role="Driver")


@app.route("/admin")
@role_required("Administrator")
def admin_dashboard():

    conn = get_db_connection()

    try:
        stats = conn.execute("""
            SELECT
                (SELECT COUNT(*) FROM ChargingStations) AS total_stations,
                (SELECT COUNT(*) FROM Chargers) AS total_chargers,
                (SELECT COUNT(*) FROM Users
                 WHERE role = 'Driver') AS total_users,
                (SELECT COUNT(*) FROM Reservations) AS total_reservations,
                (SELECT COUNT(*) FROM Chargers
                 WHERE status = 'Available') AS available_chargers,
                (SELECT COALESCE(SUM(amount), 0) FROM Payments
                 WHERE paymentStatus = 'Successful') AS total_revenue
        """).fetchone()

    finally:
        conn.close()

    return render_template(
        "admin_dashboard.html",
        role="Administrator",
        stats=stats
    )

@app.route("/admin/stations", methods=["GET", "POST"])
@role_required("Administrator")
def manage_stations():

    conn = get_db_connection()

    if request.method == "POST":
        station_name = request.form.get("stationName", "").strip()
        location = request.form.get("location", "").strip()

        if not station_name or not location:
            flash("Please fill in all required fields.", "error")
        else:
            conn.execute("""
                INSERT INTO ChargingStations
                (adminID, stationName, location)
                VALUES (?, ?, ?)
            """, (
                session["user_id"],
                station_name,
                location
            ))

            conn.commit()
            flash("Station added successfully!", "success")

        conn.close()
        return redirect(url_for("manage_stations"))

    stations = conn.execute("""
        SELECT *
        FROM ChargingStations
        ORDER BY stationID DESC
    """).fetchall()

    conn.close()

    return render_template(
        "admin_stations.html",
        stations=stations
    )


@app.route("/admin/stations/<int:station_id>/toggle", methods=["POST"])
@role_required("Administrator")
def toggle_station(station_id):

    conn = get_db_connection()

    conn.execute("""
        UPDATE ChargingStations
        SET status = CASE
            WHEN status = 'Active' THEN 'Inactive'
            ELSE 'Active'
        END
        WHERE stationID = ?
    """, (station_id,))

    conn.commit()
    conn.close()

    flash("Station status updated!", "success")

    return redirect(url_for("manage_stations"))

@app.route("/admin/chargers", methods=["GET", "POST"])
@role_required("Administrator")
def manage_chargers():

    conn = get_db_connection()

    if request.method == "POST":

        station_id = request.form.get("stationID")
        connector_type = request.form.get("connectorType", "").strip()
        charging_type = request.form.get("chargingType")
        price = request.form.get("pricePerKWh")

        try:
            price = float(price)

            station = conn.execute("""
                SELECT stationID
                FROM ChargingStations
                WHERE stationID = ? AND status = 'Active'
            """, (station_id,)).fetchone()

            if not station:
                flash("Please select an active station.", "error")

            elif not connector_type or charging_type not in ("AC", "DC") or price < 0:
                flash("Please enter valid charger information.", "error")

            else:
                conn.execute("""
                    INSERT INTO Chargers
                    (stationID, connectorType, chargingType, pricePerKWh)
                    VALUES (?, ?, ?, ?)
                """, (station_id, connector_type, charging_type, price))

                conn.commit()
                flash("Charger added successfully!", "success")

        except (ValueError, TypeError):
            flash("Please enter a valid price.", "error")

        finally:
            conn.close()

        return redirect(url_for("manage_chargers"))

    chargers = conn.execute("""
        SELECT Chargers.*, ChargingStations.stationName
        FROM Chargers
        JOIN ChargingStations
        ON Chargers.stationID = ChargingStations.stationID
        ORDER BY chargerID DESC
    """).fetchall()

    stations = conn.execute("""
        SELECT stationID, stationName
        FROM ChargingStations
        WHERE status = 'Active'
    """).fetchall()

    conn.close()

    return render_template(
        "admin_chargers.html",
        chargers=chargers,
        stations=stations
    )


@app.route("/admin/chargers/<int:charger_id>/status", methods=["POST"])
@role_required("Administrator")
def update_charger_status(charger_id):

    status = request.form.get("status")

    allowed_statuses = [
        "Available",
        "Occupied",
        "Reserved",
        "Out of Service"
    ]

    if status not in allowed_statuses:
        flash("Invalid charger status.", "error")
        return redirect(url_for("manage_chargers"))

    conn = get_db_connection()

    conn.execute("""
        UPDATE Chargers
        SET status = ?
        WHERE chargerID = ?
    """, (status, charger_id))

    conn.commit()
    conn.close()

    flash("Charger status updated!", "success")

    return redirect(url_for("manage_chargers"))

@app.route("/admin/users")
@role_required("Administrator")
def manage_users():

    conn = get_db_connection()

    users = conn.execute("""
        SELECT userID, name, email, phoneNumber, role, isActive
        FROM Users
        ORDER BY userID DESC
    """).fetchall()

    conn.close()

    return render_template(
        "admin_users.html",
        users=users
    )


@app.route("/admin/users/<int:user_id>/toggle", methods=["POST"])
@role_required("Administrator")
def toggle_user(user_id):

    if user_id == session["user_id"]:
        flash("You cannot disable your own account.", "error")
        return redirect(url_for("manage_users"))

    conn = get_db_connection()

    user = conn.execute("""
        SELECT isActive
        FROM Users
        WHERE userID = ?
    """, (user_id,)).fetchone()

    if user is None:
        conn.close()
        flash("User not found.", "error")
        return redirect(url_for("manage_users"))

    new_status = 0 if user["isActive"] == 1 else 1

    conn.execute("""
        UPDATE Users
        SET isActive = ?
        WHERE userID = ?
    """, (new_status, user_id))

    conn.commit()
    conn.close()

    flash("User status updated successfully!", "success")

    return redirect(url_for("manage_users"))

from datetime import datetime

@app.route("/admin/reports", methods=["GET", "POST"])
@role_required("Administrator")
def admin_reports():

    from datetime import datetime, timedelta

    conn = get_db_connection()

    # Generate and save a report
    if request.method == "POST":

        report_type = request.form.get("reportType")

        if report_type not in ["Daily", "Weekly", "Monthly"]:
            conn.close()
            flash("Invalid report type.", "error")
            return redirect(url_for("admin_reports"))

        conn.execute("""
            INSERT INTO UsageReports
            (adminID, generatedDate, reportType)
            VALUES (?, ?, ?)
        """, (
            session["user_id"],
            now_riyadh().strftime("%Y-%m-%d %H:%M:%S"),
            report_type
        ))

        conn.commit()
        conn.close()

        flash("Report generated successfully!", "success")
        return redirect(url_for("admin_reports", period=report_type))

    # Select reporting period
    period = request.args.get("period", "Monthly")

    if period not in ["Daily", "Weekly", "Monthly"]:
        period = "Monthly"

    today = now_riyadh().date()

    if period == "Daily":
        start_date = today
        end_date = today + timedelta(days=1)

    elif period == "Weekly":
        start_date = today - timedelta(days=6)
        end_date = today + timedelta(days=1)

    else:
        start_date = today.replace(day=1)

        if today.month == 12:
            end_date = today.replace(
                year=today.year + 1, month=1, day=1
            )
        else:
            end_date = today.replace(
                month=today.month + 1, day=1
            )

    start = start_date.strftime("%Y-%m-%d")
    end = end_date.strftime("%Y-%m-%d")

    # General statistics
    stats = conn.execute("""
        SELECT
            (SELECT COUNT(*) FROM ChargingStations)
                AS total_stations,

            (SELECT COUNT(*) FROM Chargers)
                AS total_chargers,

            (SELECT COUNT(*) FROM Users WHERE role = 'Driver')
                AS total_users,

            (SELECT COUNT(*) FROM Reservations)
                AS total_reservations,

            (SELECT COUNT(*) FROM ChargingSessions
             WHERE status = 'Completed')
                AS completed_sessions,

            (SELECT COALESCE(SUM(amount), 0) FROM Payments
             WHERE paymentStatus = 'Successful')
                AS total_revenue
    """).fetchone()

    # 1. Station Usage Report
    station_usage = conn.execute("""
        SELECT
            ChargingStations.stationName,
            COUNT(ChargingSessions.sessionID) AS total_sessions
        FROM ChargingStations
        LEFT JOIN Chargers
            ON ChargingStations.stationID = Chargers.stationID
        LEFT JOIN Reservations
            ON Chargers.chargerID = Reservations.chargerID
        LEFT JOIN ChargingSessions
            ON Reservations.reservationID = ChargingSessions.reservationID
            AND date(ChargingSessions.startTime) >= ?
            AND date(ChargingSessions.startTime) < ?
        GROUP BY ChargingStations.stationID,
                 ChargingStations.stationName
        ORDER BY total_sessions DESC
    """, (start, end)).fetchall()

    # 2. Reservation Report
    reservation_report = conn.execute("""
        SELECT status, COUNT(*) AS total
        FROM Reservations
        WHERE date(startTime) >= ?
          AND date(startTime) < ?
        GROUP BY status
        ORDER BY status
    """, (start, end)).fetchall()

    # 3. Charging Session Report
    session_report = conn.execute("""
        SELECT
            status,
            COUNT(*) AS total_sessions,
            COALESCE(SUM(energyConsumed), 0) AS total_energy
        FROM ChargingSessions
        WHERE date(startTime) >= ?
          AND date(startTime) < ?
        GROUP BY status
        ORDER BY status
    """, (start, end)).fetchall()

    # 4. Revenue Report
    revenue_report = conn.execute("""
        SELECT
            date(paymentDate) AS payment_day,
            COUNT(*) AS total_payments,
            COALESCE(SUM(amount), 0) AS total_revenue
        FROM Payments
        WHERE paymentStatus = 'Successful'
          AND paymentDate IS NOT NULL
          AND date(paymentDate) >= ?
          AND date(paymentDate) < ?
        GROUP BY date(paymentDate)
        ORDER BY payment_day
    """, (start, end)).fetchall()

    # Previous generated reports
    reports = conn.execute("""
        SELECT UsageReports.*, Users.name AS adminName
        FROM UsageReports
        JOIN Users ON UsageReports.adminID = Users.userID
        ORDER BY reportID DESC
    """).fetchall()

    conn.close()

    return render_template(
        "admin_reports.html",
        stats=stats,
        reports=reports,
        period=period,
        station_usage=station_usage,
        reservation_report=reservation_report,
        session_report=session_report,
        revenue_report=revenue_report
    )

if __name__ == "__main__":
    app.run(debug=False)
