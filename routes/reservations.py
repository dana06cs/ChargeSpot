from time_utils import now_riyadh
from datetime import datetime, timedelta
import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from database import get_db_connection
from routes.auth import role_required


reservations = Blueprint("reservations", __name__, url_prefix="/reservations")

# The team can adjust this with Student 3's check-in policy.
CHECK_IN_GRACE_MINUTES = 15
ENERGY_STEP_KWH = 1.0


def _as_db_time(value):
    return value.strftime("%Y-%m-%d %H:%M:%S")


def _parse_form_time(value):
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def _expire_missed_reservations(conn, now=None):
    """Expire confirmed bookings after the check-in grace window."""
    now = now or now_riyadh()
    cutoff = now - timedelta(minutes=CHECK_IN_GRACE_MINUTES)
    conn.execute(
        """
        UPDATE Reservations
        SET status = 'Expired'
        WHERE status = 'Confirmed' AND startTime <= ?
        """,
        (_as_db_time(cutoff),),
    )


def _get_driver_reservation(conn, reservation_id, driver_id):
    return conn.execute(
        """
        SELECT r.*, c.connectorType, c.chargingType, c.pricePerKWh,
               c.chargerID, s.stationName, s.location
        FROM Reservations AS r
        JOIN Chargers AS c ON c.chargerID = r.chargerID
        JOIN ChargingStations AS s ON s.stationID = c.stationID
        WHERE r.reservationID = ? AND r.driverID = ?
        """,
        (reservation_id, driver_id),
    ).fetchone()


def _available_chargers(conn):
    return conn.execute(
        """
        SELECT c.chargerID, c.connectorType, c.chargingType,
               c.pricePerKWh, c.status AS chargerStatus,
               s.stationName, s.location
        FROM Chargers AS c
        JOIN ChargingStations AS s ON s.stationID = c.stationID
        WHERE s.status = 'Active' AND c.status != 'Out of Service'
        ORDER BY s.stationName, c.chargerID
        """
    ).fetchall()


def _complete_overdue_sessions(conn, charger_id, now):
    """Close demo sessions whose reservation window has already ended."""
    overdue = conn.execute(
        """
        SELECT cs.sessionID, cs.reservationID, cs.energyConsumed,
               r.endTime, c.pricePerKWh
        FROM ChargingSessions AS cs
        JOIN Reservations AS r ON r.reservationID = cs.reservationID
        JOIN Chargers AS c ON c.chargerID = r.chargerID
        WHERE r.chargerID = ? AND cs.status = 'In Progress'
          AND r.endTime <= ?
        """,
        (charger_id, _as_db_time(now)),
    ).fetchall()

    for stale in overdue:
        conn.execute(
            """
            UPDATE ChargingSessions
            SET endTime = ?, totalCost = ?, status = 'Completed'
            WHERE sessionID = ? AND status = 'In Progress'
            """,
            (
                stale["endTime"],
                round(stale["energyConsumed"] * stale["pricePerKWh"], 2),
                stale["sessionID"],
            ),
        )
        conn.execute(
            "UPDATE Reservations SET status = 'Completed' WHERE reservationID = ?",
            (stale["reservationID"],),
        )


@reservations.route("/", methods=["GET"])
@role_required("Driver")
def my_reservations():
    conn = get_db_connection()
    try:
        _expire_missed_reservations(conn)
        conn.commit()
        rows = conn.execute(
            """
            SELECT r.*, c.connectorType, c.chargingType, c.pricePerKWh,
                   c.chargerID, s.stationName, s.location,
                   cs.sessionID
            FROM Reservations AS r
            JOIN Chargers AS c ON c.chargerID = r.chargerID
            JOIN ChargingStations AS s ON s.stationID = c.stationID
            LEFT JOIN ChargingSessions AS cs
                ON cs.reservationID = r.reservationID
            WHERE r.driverID = ?
  AND r.status IN ('Confirmed', 'Checked In')
ORDER BY r.startTime
            """,
            (session["user_id"],),
        ).fetchall()
        return render_template("reservations.html", reservations=rows)
    finally:
        conn.close()


@reservations.route("/new", methods=["GET", "POST"])
@role_required("Driver")
def new_reservation():
    conn = get_db_connection()
    try:
        chargers = _available_chargers(conn)
        selected_charger = request.args.get("charger_id", "")

        if request.method == "POST":
            selected_charger = request.form.get("charger_id", "")
            start_raw = request.form.get("startTime", "")
            end_raw = request.form.get("endTime", "")
            start = _parse_form_time(start_raw)
            end = _parse_form_time(end_raw)

            try:
                charger_id = int(selected_charger)
            except (TypeError, ValueError):
                charger_id = None

            if charger_id is None or not start or not end:
                flash("Choose a charger, start time, and end time.", "error")
            elif end <= start:
                flash("The end time must be later than the start time.", "error")
            elif start <= now_riyadh():
                flash("Choose a start time in the future.", "error")
            else:
                charger = conn.execute(
                    """
                    SELECT c.chargerID
                    FROM Chargers AS c
                    JOIN ChargingStations AS s ON s.stationID = c.stationID
                    WHERE c.chargerID = ? AND c.status != 'Out of Service'
                      AND s.status = 'Active'
                    """,
                    (charger_id,),
                ).fetchone()

                if charger is None:
                    flash("That charger is not available for booking.", "error")
                else:
                    _expire_missed_reservations(conn)
                    conflict = conn.execute(
                        """
                        SELECT reservationID
                        FROM Reservations
                        WHERE chargerID = ?
                          AND status IN ('Confirmed', 'Checked In')
                          AND startTime < ? AND endTime > ?
                        LIMIT 1
                        """,
                        (charger_id, _as_db_time(end), _as_db_time(start)),
                    ).fetchone()

                    if conflict:
                        flash("That charger is already booked for this time.", "error")
                    else:
                        conn.execute(
                            """
                            INSERT INTO Reservations
                                (driverID, chargerID, startTime, endTime, status)
                            VALUES (?, ?, ?, ?, 'Confirmed')
                            """,
                            (
                                session["user_id"],
                                charger_id,
                                _as_db_time(start),
                                _as_db_time(end),
                            ),
                        )
                        conn.commit()
                        flash("Reservation confirmed.", "success")
                        return redirect(url_for("reservations.my_reservations"))

            chargers = _available_chargers(conn)

        return render_template(
            "reservation_new.html",
            chargers=chargers,
            selected_charger=selected_charger,
            min_time=now_riyadh().strftime("%Y-%m-%dT%H:%M"),
            start_value=request.form.get("startTime", "") if request.method == "POST" else "",
            end_value=request.form.get("endTime", "") if request.method == "POST" else "",
        )
    finally:
        conn.close()


@reservations.route("/<int:reservation_id>/edit", methods=["GET", "POST"])
@role_required("Driver")
def edit_reservation(reservation_id):
    conn = get_db_connection()
    try:
        _expire_missed_reservations(conn)
        conn.commit()
        row = _get_driver_reservation(conn, reservation_id, session["user_id"])
        if row is None:
            flash("Reservation not found.", "error")
            return redirect(url_for("reservations.my_reservations"))
        if row["status"] != "Confirmed":
            flash("Only confirmed reservations can be changed.", "error")
            return redirect(url_for("reservations.my_reservations"))

        if request.method == "POST":
            start_raw = request.form.get("startTime", "")
            end_raw = request.form.get("endTime", "")
            start = _parse_form_time(start_raw)
            end = _parse_form_time(end_raw)
            if not start or not end:
                flash("Choose both a start and end time.", "error")
            elif end <= start:
                flash("The end time must be later than the start time.", "error")
            elif start <= now_riyadh():
                flash("Choose a start time in the future.", "error")
            else:
                _expire_missed_reservations(conn)
                conflict = conn.execute(
                    """
                    SELECT reservationID
                    FROM Reservations
                    WHERE chargerID = ? AND reservationID != ?
                      AND status IN ('Confirmed', 'Checked In')
                      AND startTime < ? AND endTime > ?
                    LIMIT 1
                    """,
                    (
                        row["chargerID"], reservation_id,
                        _as_db_time(end), _as_db_time(start),
                    ),
                ).fetchone()
                if conflict:
                    flash("That charger is already booked for this time.", "error")
                else:
                    conn.execute(
                        """
                        UPDATE Reservations SET startTime = ?, endTime = ?
                        WHERE reservationID = ? AND driverID = ?
                        """,
                        (_as_db_time(start), _as_db_time(end),
                         reservation_id, session["user_id"]),
                    )
                    conn.commit()
                    flash("Reservation updated.", "success")
                    return redirect(url_for("reservations.my_reservations"))

            row = _get_driver_reservation(conn, reservation_id, session["user_id"])

        return render_template(
            "reservation_edit.html",
            reservation=row,
            start_value=row["startTime"].replace(" ", "T")[:16],
            end_value=row["endTime"].replace(" ", "T")[:16],
            form_start_value=request.form.get("startTime", "") if request.method == "POST" else "",
            form_end_value=request.form.get("endTime", "") if request.method == "POST" else "",
            min_time=now_riyadh().strftime("%Y-%m-%dT%H:%M"),
        )
    finally:
        conn.close()


@reservations.route("/<int:reservation_id>/cancel", methods=["POST"])
@role_required("Driver")
def cancel_reservation(reservation_id):
    conn = get_db_connection()
    try:
        cursor = conn.execute(
            """
            UPDATE Reservations SET status = 'Cancelled'
            WHERE reservationID = ? AND driverID = ? AND status = 'Confirmed'
            """,
            (reservation_id, session["user_id"]),
        )
        conn.commit()
        if cursor.rowcount:
            flash("Reservation cancelled.", "success")
        else:
            flash("This reservation cannot be cancelled.", "error")
        return redirect(url_for("reservations.my_reservations"))
    finally:
        conn.close()


@reservations.route("/<int:reservation_id>/check-in", methods=["POST"])
@role_required("Driver")
def check_in(reservation_id):
    conn = get_db_connection()
    try:
        _expire_missed_reservations(conn)
        row = _get_driver_reservation(conn, reservation_id, session["user_id"])
        now = now_riyadh()
        if row is None or row["status"] != "Confirmed":
            flash("This reservation cannot be checked in.", "error")
        else:
            start = datetime.fromisoformat(row["startTime"])
            earliest = start - timedelta(minutes=CHECK_IN_GRACE_MINUTES)
            latest = start + timedelta(minutes=CHECK_IN_GRACE_MINUTES)
            if now < earliest:
                flash("Check-in opens 15 minutes before your reservation.", "error")
            elif now > latest:
                conn.execute(
                    "UPDATE Reservations SET status = 'Expired' WHERE reservationID = ?",
                    (reservation_id,),
                )
                flash("The check-in window has passed; this reservation expired.", "error")
            else:
                conn.execute(
                    """
                    UPDATE Reservations
                    SET status = 'Checked In', checkInTime = ?
                    WHERE reservationID = ? AND driverID = ?
                    """,
                    (_as_db_time(now), reservation_id, session["user_id"]),
                )
                flash("Check-in complete. You can start charging.", "success")
        conn.commit()
        return redirect(url_for("reservations.my_reservations"))
    finally:
        conn.close()


@reservations.route("/sessions/start/<int:reservation_id>", methods=["POST"])
@role_required("Driver")
def start_session(reservation_id):
    conn = get_db_connection()
    try:
        row = _get_driver_reservation(conn, reservation_id, session["user_id"])
        if row is None or row["status"] != "Checked In":
            flash("Check in to a valid reservation before starting a session.", "error")
            return redirect(url_for("reservations.my_reservations"))

        now = now_riyadh()
        reservation_start = datetime.fromisoformat(row["startTime"])
        reservation_end = datetime.fromisoformat(row["endTime"])
        earliest_start = reservation_start - timedelta(minutes=CHECK_IN_GRACE_MINUTES)
        if now < earliest_start or now > reservation_end:
            flash("Start charging during your reserved time.", "error")
            return redirect(url_for("reservations.my_reservations"))

        existing = conn.execute(
            "SELECT sessionID FROM ChargingSessions WHERE reservationID = ?",
            (reservation_id,),
        ).fetchone()
        if existing:
            return redirect(url_for("reservations.session_detail", session_id=existing["sessionID"]))

        _complete_overdue_sessions(conn, row["chargerID"], now)
        conn.commit()
        occupied = conn.execute(
            """
            SELECT cs.sessionID
            FROM ChargingSessions AS cs
            JOIN Reservations AS r ON r.reservationID = cs.reservationID
            WHERE r.chargerID = ? AND cs.status = 'In Progress'
            LIMIT 1
            """,
            (row["chargerID"],),
        ).fetchone()
        if occupied:
            flash("This charger already has an active session.", "error")
            return redirect(url_for("reservations.my_reservations"))

        cursor = conn.execute(
            """
            INSERT INTO ChargingSessions (reservationID, startTime, status)
            VALUES (?, ?, 'In Progress')
            """,
            (reservation_id, _as_db_time(now_riyadh())),
        )
        conn.execute(
            "UPDATE Chargers SET status = 'Occupied' WHERE chargerID = ?",
            (row["chargerID"],),
        )
        conn.commit()
        return redirect(url_for("reservations.session_detail", session_id=cursor.lastrowid))
    except sqlite3.IntegrityError:
        conn.rollback()
        flash("A charging session already exists for this reservation.", "error")
        return redirect(url_for("reservations.my_reservations"))
    finally:
        conn.close()


def _get_driver_session(conn, session_id, driver_id):
    return conn.execute(
        """
        SELECT cs.*, r.driverID, r.reservationID, r.startTime AS reservationStart,
               r.endTime AS reservationEnd, c.chargerID, c.connectorType,
               c.chargingType, c.pricePerKWh, s.stationName, s.location,
               v.batteryCapacity
        FROM ChargingSessions AS cs
        JOIN Reservations AS r ON r.reservationID = cs.reservationID
        JOIN Chargers AS c ON c.chargerID = r.chargerID
        JOIN ChargingStations AS s ON s.stationID = c.stationID
        JOIN Users AS u ON u.userID = r.driverID
        LEFT JOIN Vehicles AS v ON v.driverID = u.userID
        WHERE cs.sessionID = ? AND r.driverID = ?
        ORDER BY v.vehicleID
        LIMIT 1
        """,
        (session_id, driver_id),
    ).fetchone()


@reservations.route("/sessions/<int:session_id>", methods=["GET"])
@role_required("Driver")
def session_detail(session_id):
    conn = get_db_connection()
    try:
        row = _get_driver_session(conn, session_id, session["user_id"])
        if row is None:
            flash("Charging session not found.", "error")
            return redirect(url_for("reservations.my_reservations"))
        return render_template("charging_session.html", charging_session=row)
    finally:
        conn.close()


@reservations.route("/sessions/<int:session_id>/add-energy", methods=["POST"])
@role_required("Driver")
def add_simulated_energy(session_id):
    conn = get_db_connection()
    try:
        row = _get_driver_session(conn, session_id, session["user_id"])
        if row is None or row["status"] != "In Progress":
            flash("Energy can only be added to an active session.", "error")
        elif row["batteryCapacity"] is not None and row["energyConsumed"] >= row["batteryCapacity"]:
            flash("The vehicle battery capacity has been reached.", "error")
        else:
            energy = min(
                row["energyConsumed"] + ENERGY_STEP_KWH,
                row["batteryCapacity"] if row["batteryCapacity"] is not None else float("inf"),
            )
            cost = round(energy * row["pricePerKWh"], 2)
            conn.execute(
                """
                UPDATE ChargingSessions
                SET energyConsumed = ?, totalCost = ?
                WHERE sessionID = ?
                """,
                (energy, cost, session_id),
            )
            flash("Added 1 kWh to the demo session.", "success")
        conn.commit()
        return redirect(url_for("reservations.session_detail", session_id=session_id))
    finally:
        conn.close()


@reservations.route("/sessions/<int:session_id>/end", methods=["POST"])
@role_required("Driver")
def end_session(session_id):
    conn = get_db_connection()
    try:
        row = _get_driver_session(conn, session_id, session["user_id"])
        if row is None or row["status"] != "In Progress":
            flash("This charging session is already complete or unavailable.", "error")
            return redirect(url_for("reservations.my_reservations"))

        total_cost = round(row["energyConsumed"] * row["pricePerKWh"], 2)
        now = now_riyadh()
        conn.execute(
            """
            UPDATE ChargingSessions
            SET endTime = ?, totalCost = ?, status = 'Completed'
            WHERE sessionID = ?
            """,
            (_as_db_time(now), total_cost, session_id),
        )
        conn.execute(
            "UPDATE Reservations SET status = 'Completed' WHERE reservationID = ?",
            (row["reservationID"],),
        )
        conn.execute(
            "UPDATE Chargers SET status = 'Available' WHERE chargerID = ? AND status = 'Occupied'",
            (row["chargerID"],),
        )
        conn.commit()
        flash("Session complete. The total cost is ready for payment.", "success")
        return redirect(url_for("reservations.session_detail", session_id=session_id))
    finally:
        conn.close()
