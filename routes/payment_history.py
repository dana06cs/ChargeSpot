from time_utils import now_riyadh
from datetime import datetime

from flask import (
    Blueprint, render_template, request, redirect,
    url_for, session, flash, abort
)

from database import get_db_connection
from routes.auth import role_required

payment_history = Blueprint("payment_history", __name__)

ALLOWED_PAYMENT_METHODS = ("Credit Card", "Apple Pay", "STC Pay")


@payment_history.route("/driver/payment/<int:session_id>", methods=["GET", "POST"])
@role_required("Driver")
def payment_page(session_id):
    conn = get_db_connection()
    try:
        charging_session = conn.execute("""
            SELECT cs.sessionID, cs.startTime, cs.endTime,
                   cs.energyConsumed, cs.totalCost, cs.status,
                   st.stationName, c.chargerID, c.connectorType, c.chargingType,
                   p.paymentID, p.paymentStatus, p.paymentMethod
            FROM ChargingSessions AS cs
            JOIN Reservations AS r ON cs.reservationID = r.reservationID
            JOIN Chargers AS c ON r.chargerID = c.chargerID
            JOIN ChargingStations AS st ON c.stationID = st.stationID
            LEFT JOIN Payments AS p ON p.sessionID = cs.sessionID
            WHERE cs.sessionID = ? AND r.driverID = ?
        """, (session_id, session["user_id"])).fetchone()

        if charging_session is None:
            abort(404)

        if charging_session["status"] != "Completed":
            flash("Payment is available only after the charging session is completed.", "error")
            return redirect(url_for("driver_dashboard"))

        if request.method == "POST":
            method = request.form.get("paymentMethod", "")
            simulate_failure = request.form.get("simulateFailure") == "yes"

            if method not in ALLOWED_PAYMENT_METHODS:
                flash("Please select a valid payment method.", "error")
                return redirect(url_for("payment_history.payment_page", session_id=session_id))

            # Demo payment simulation. The checkbox is for testing the Failed/retry flow only.
            new_status = "Failed" if simulate_failure else "Successful"
            payment_date = now_riyadh().strftime("%Y-%m-%d %H:%M:%S")

            existing_payment = conn.execute(
                "SELECT paymentID, paymentStatus FROM Payments WHERE sessionID = ?",
                (session_id,)
            ).fetchone()

            if existing_payment and existing_payment["paymentStatus"] == "Successful":
                flash("This session has already been paid successfully.", "error")
                return redirect(url_for("payment_history.payment_confirmation", payment_id=existing_payment["paymentID"]))

            if existing_payment:
                conn.execute("""
                    UPDATE Payments
                    SET amount = ?, paymentStatus = ?, paymentDate = ?, paymentMethod = ?
                    WHERE paymentID = ?
                """, (
                    charging_session["totalCost"], new_status,
                    payment_date, method, existing_payment["paymentID"]
                ))
                payment_id = existing_payment["paymentID"]
            else:
                cursor = conn.execute("""
                    INSERT INTO Payments
                    (sessionID, amount, paymentStatus, paymentDate, paymentMethod)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    session_id, charging_session["totalCost"],
                    new_status, payment_date, method
                ))
                payment_id = cursor.lastrowid

            conn.commit()
            return redirect(url_for("payment_history.payment_confirmation", payment_id=payment_id))

        saved_method = conn.execute(
            "SELECT paymentType FROM Users WHERE userID = ?",
            (session["user_id"],)
        ).fetchone()["paymentType"]

        return render_template(
            "payment.html",
            charging_session=charging_session,
            saved_method=saved_method,
            payment_methods=ALLOWED_PAYMENT_METHODS
        )
    finally:
        conn.close()


@payment_history.route("/driver/payment/confirmation/<int:payment_id>")
@role_required("Driver")
def payment_confirmation(payment_id):
    conn = get_db_connection()
    try:
        payment = conn.execute("""
            SELECT p.paymentID, p.sessionID, p.amount, p.paymentStatus,
                   p.paymentDate, p.paymentMethod
            FROM Payments AS p
            JOIN ChargingSessions AS cs ON p.sessionID = cs.sessionID
            JOIN Reservations AS r ON cs.reservationID = r.reservationID
            WHERE p.paymentID = ? AND r.driverID = ?
        """, (payment_id, session["user_id"])).fetchone()

        if payment is None:
            abort(404)

        return render_template("payment_confirmation.html", payment=payment)
    finally:
        conn.close()


@payment_history.route("/driver/payment-method", methods=["GET", "POST"])
@role_required("Driver")
def saved_payment_method():
    conn = get_db_connection()
    try:
        if request.method == "POST":
            method = request.form.get("paymentMethod", "")
            if method and method not in ALLOWED_PAYMENT_METHODS:
                flash("Please select a valid payment method.", "error")
                return redirect(url_for("payment_history.saved_payment_method"))

            # An empty value removes the saved preference.
            conn.execute(
                "UPDATE Users SET paymentType = ? WHERE userID = ?",
                (method or None, session["user_id"])
            )
            conn.commit()
            flash("Preferred payment method updated.", "success")
            return redirect(url_for("payment_history.saved_payment_method"))

        user = conn.execute(
            "SELECT paymentType FROM Users WHERE userID = ?",
            (session["user_id"],)
        ).fetchone()
        return render_template(
            "saved_payment_method.html",
            saved_method=user["paymentType"],
            payment_methods=ALLOWED_PAYMENT_METHODS
        )
    finally:
        conn.close()


@payment_history.route("/driver/reservation-history")
@role_required("Driver")
def reservation_history():
    conn = get_db_connection()
    try:
        reservations = conn.execute("""
            SELECT r.reservationID, r.startTime, r.endTime, r.status,
                   c.chargerID, c.connectorType, c.chargingType,
                   st.stationName, cs.sessionID
            FROM Reservations AS r
            JOIN Chargers AS c ON r.chargerID = c.chargerID
            JOIN ChargingStations AS st ON c.stationID = st.stationID
            LEFT JOIN ChargingSessions AS cs
                ON cs.reservationID = r.reservationID
            WHERE r.driverID = ?
              AND r.status IN ('Completed', 'Cancelled', 'Expired')
            ORDER BY r.startTime DESC
        """, (session["user_id"],)).fetchall()

        return render_template(
            "reservation_history.html",
            reservations=reservations
        )
    finally:
        conn.close()


@payment_history.route("/driver/charging-history")
@role_required("Driver")
def charging_payment_history():
    conn = get_db_connection()
    try:
        records = conn.execute("""
            SELECT cs.sessionID, st.stationName,
                   cs.startTime, cs.endTime,
                   cs.energyConsumed, cs.totalCost, cs.status AS sessionStatus,
                   COALESCE(p.paymentStatus, 'Not Paid') AS paymentStatus,
                   p.paymentID
            FROM ChargingSessions AS cs
            JOIN Reservations AS r ON cs.reservationID = r.reservationID
            JOIN Chargers AS c ON r.chargerID = c.chargerID
            JOIN ChargingStations AS st ON c.stationID = st.stationID
            LEFT JOIN Payments AS p ON p.sessionID = cs.sessionID
            WHERE r.driverID = ?
            ORDER BY cs.startTime DESC
        """, (session["user_id"],)).fetchall()

        return render_template("charging_history.html", records=records)
    finally:
        conn.close()
