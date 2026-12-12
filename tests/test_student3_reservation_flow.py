from time_utils import now_riyadh
"""Isolated regression tests for Student 3's reservation and charging flow."""

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

import database
from werkzeug.security import generate_password_hash

from app import app


class Student3ReservationFlowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory(prefix="chargespot-student3-")
        self.original_database = database.DATABASE
        database.DATABASE = Path(self.temp_dir.name) / "test.db"
        database.init_db()

        conn = database.get_db_connection()
        for name, email, role in (
            ("Test Admin", "admin@example.test", "Administrator"),
            ("Test Driver", "driver@example.test", "Driver"),
            ("Other Driver", "other@example.test", "Driver"),
        ):
            conn.execute(
                "INSERT INTO Users (name, email, passwordHash, role) VALUES (?, ?, ?, ?)",
                (name, email, generate_password_hash("test-password"), role),
            )
        conn.execute(
            "INSERT INTO Vehicles (driverID, plateNumber, connectorType, batteryCapacity) "
            "VALUES (2, 'TEST-123', 'Type 2', 70)"
        )
        conn.execute(
            "INSERT INTO ChargingStations (adminID, stationName, location) "
            "VALUES (1, 'Test Station', 'Riyadh')"
        )
        conn.execute(
            "INSERT INTO Chargers (stationID, connectorType, chargingType, pricePerKWh) "
            "VALUES (1, 'Type 2', 'AC', 0.75)"
        )
        conn.commit()
        conn.close()

        app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
        self.driver = self.client_for(2)
        self.other_driver = self.client_for(3)

    def tearDown(self):
        database.DATABASE = self.original_database
        self.temp_dir.cleanup()

    @staticmethod
    def client_for(user_id):
        client = app.test_client()
        with client.session_transaction() as user_session:
            user_session["user_id"] = user_id
        return client

    @staticmethod
    def form_time(value):
        return value.strftime("%Y-%m-%dT%H:%M")

    def book(self, client, start, end):
        return client.post(
            "/reservations/new",
            data={
                "charger_id": "1",
                "startTime": self.form_time(start),
                "endTime": self.form_time(end),
            },
            follow_redirects=True,
        )

    def reservation_status(self, reservation_id):
        conn = database.get_db_connection()
        try:
            return conn.execute(
                "SELECT status FROM Reservations WHERE reservationID = ?",
                (reservation_id,),
            ).fetchone()["status"]
        finally:
            conn.close()

    def test_booking_conflict_edit_ownership_cancel_and_rebook(self):
        now = now_riyadh()
        first_start = (now + timedelta(hours=1)).replace(second=0, microsecond=0)
        first_end = first_start + timedelta(minutes=30)
        first_response = self.book(self.driver, first_start, first_end)
        self.assertIn("Reservation confirmed.", first_response.get_data(as_text=True))

        conn = database.get_db_connection()
        first_id = conn.execute(
            "SELECT MAX(reservationID) FROM Reservations"
        ).fetchone()[0]
        conn.close()
        reservations_page = self.driver.get("/reservations/")
        self.assertIn(f"#{first_id}", reservations_page.get_data(as_text=True))

        overlap = self.book(self.other_driver, first_start, first_end)
        self.assertIn("already booked", overlap.get_data(as_text=True).lower())

        second_start = first_end + timedelta(minutes=15)
        second_end = second_start + timedelta(minutes=30)
        self.book(self.other_driver, second_start, second_end)
        conn = database.get_db_connection()
        second_id = conn.execute(
            "SELECT MAX(reservationID) FROM Reservations"
        ).fetchone()[0]
        conn.close()

        conflicting_edit = self.driver.post(
            f"/reservations/{first_id}/edit",
            data={"startTime": self.form_time(second_start), "endTime": self.form_time(second_end)},
            follow_redirects=True,
        )
        self.assertIn("already booked", conflicting_edit.get_data(as_text=True).lower())

        other_edit = self.other_driver.get(
            f"/reservations/{first_id}/edit", follow_redirects=True
        )
        self.assertIn("Reservation not found.", other_edit.get_data(as_text=True))
        self.other_driver.post(f"/reservations/{first_id}/cancel")
        self.assertEqual(self.reservation_status(first_id), "Confirmed")

        new_start = second_end + timedelta(minutes=15)
        new_end = new_start + timedelta(minutes=30)
        updated = self.driver.post(
            f"/reservations/{first_id}/edit",
            data={"startTime": self.form_time(new_start), "endTime": self.form_time(new_end)},
            follow_redirects=True,
        )
        self.assertIn("Reservation updated.", updated.get_data(as_text=True))

        self.driver.post(f"/reservations/{first_id}/cancel")
        self.assertEqual(self.reservation_status(first_id), "Cancelled")
        available_again = self.book(self.other_driver, new_start, new_end)
        self.assertIn("Reservation confirmed.", available_again.get_data(as_text=True))
        self.assertEqual(self.reservation_status(second_id), "Confirmed")

    def test_checkin_session_energy_cost_and_demo_payment(self):
        start = (now_riyadh() + timedelta(minutes=5)).replace(second=0, microsecond=0)
        end = start + timedelta(minutes=30)
        self.book(self.driver, start, end)
        conn = database.get_db_connection()
        reservation_id = conn.execute(
            "SELECT MAX(reservationID) FROM Reservations"
        ).fetchone()[0]
        conn.close()

        # Starting before check-in must not create a session.
        self.driver.post(f"/reservations/sessions/start/{reservation_id}")
        conn = database.get_db_connection()
        self.assertEqual(
            conn.execute("SELECT COUNT(*) FROM ChargingSessions").fetchone()[0], 0
        )
        conn.close()

        self.driver.post(f"/reservations/{reservation_id}/check-in")
        self.assertEqual(self.reservation_status(reservation_id), "Checked In")
        self.driver.post(f"/reservations/sessions/start/{reservation_id}")
        conn = database.get_db_connection()
        session_id = conn.execute(
            "SELECT sessionID FROM ChargingSessions WHERE reservationID = ?",
            (reservation_id,),
        ).fetchone()[0]
        conn.close()

        self.driver.post(f"/reservations/sessions/{session_id}/add-energy")
        self.driver.post(f"/reservations/sessions/{session_id}/add-energy")
        self.driver.post(f"/reservations/sessions/{session_id}/end")
        conn = database.get_db_connection()
        completed = conn.execute(
            "SELECT energyConsumed, totalCost, status, endTime FROM ChargingSessions "
            "WHERE sessionID = ?",
            (session_id,),
        ).fetchone()
        conn.close()
        self.assertEqual(completed["energyConsumed"], 2.0)
        self.assertEqual(completed["totalCost"], 1.5)
        self.assertEqual(completed["status"], "Completed")
        self.assertIsNotNone(completed["endTime"])

        confirmation = self.driver.post(
            f"/driver/payment/{session_id}",
            data={"paymentMethod": "Credit Card"},
            follow_redirects=True,
        )
        confirmation_text = confirmation.get_data(as_text=True)
        self.assertIn("Payment Successful", confirmation_text)
        self.assertIn("1.50", confirmation_text)
        conn = database.get_db_connection()
        payment = conn.execute(
            "SELECT amount, paymentStatus FROM Payments WHERE sessionID = ?",
            (session_id,),
        ).fetchone()
        conn.close()
        self.assertEqual(payment["amount"], 1.5)
        self.assertEqual(payment["paymentStatus"], "Successful")

    def test_missed_booking_expires_when_reservation_page_is_used(self):
        now = now_riyadh()
        start = now - timedelta(minutes=16)
        end = now + timedelta(minutes=10)
        conn = database.get_db_connection()
        cursor = conn.execute(
            "INSERT INTO Reservations (driverID, chargerID, startTime, endTime, status) "
            "VALUES (2, 1, ?, ?, 'Confirmed')",
            (
                start.strftime("%Y-%m-%d %H:%M:%S"),
                end.strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        reservation_id = cursor.lastrowid
        conn.commit()
        conn.close()

        self.driver.get("/reservations/")
        self.assertEqual(self.reservation_status(reservation_id), "Expired")


if __name__ == "__main__":
    unittest.main()
