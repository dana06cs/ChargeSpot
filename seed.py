
import os
from dotenv import load_dotenv
from database import get_db_connection, init_db
from werkzeug.security import generate_password_hash

load_dotenv()

def seed_data():
    init_db()
    conn = get_db_connection()

    try:
        # Create administrator account
        conn.execute("""
            INSERT OR IGNORE INTO Users
            (name, email, passwordHash, phoneNumber, role)
            VALUES (?, ?, ?, ?, ?)
        """, (
            "ChargeSpot Admin",
            "admin@chargespot.com",
            generate_password_hash(os.environ["ADMIN_PASSWORD"]),
            "0500000001",
            "Administrator"
        ))

        # Create driver account
        conn.execute("""
            INSERT OR IGNORE INTO Users
            (name, email, passwordHash, phoneNumber, role)
            VALUES (?, ?, ?, ?, ?)
        """, (
            "Test Driver",
            "driver@chargespot.com",
            generate_password_hash(os.environ["DRIVER_PASSWORD"]),
            "0500000002",
            "Driver"
        ))

        # Get user IDs
        admin_id = conn.execute(
            "SELECT userID FROM Users WHERE email = ?",
            ("admin@chargespot.com",)
        ).fetchone()["userID"]

        driver_id = conn.execute(
            "SELECT userID FROM Users WHERE email = ?",
            ("driver@chargespot.com",)
        ).fetchone()["userID"]

        # Create sample vehicle
        conn.execute("""
            INSERT OR IGNORE INTO Vehicles
            (driverID, plateNumber, connectorType, batteryCapacity)
            VALUES (?, ?, ?, ?)
        """, (driver_id, "ABC1234", "Type 2", 75))

        # Sample charging stations
        stations = [
            ("ChargeSpot Olaya", "Olaya, Riyadh", 24.711, 46.674),
            ("ChargeSpot Malqa", "Al Malqa, Riyadh", 24.806, 46.614),
            ("ChargeSpot Nakheel", "Al Nakheel, Riyadh", 24.751, 46.632)
        ]

        for name, location, latitude, longitude in stations:

            existing = conn.execute("""
                SELECT stationID FROM ChargingStations
                WHERE stationName = ? AND location = ?
            """, (name, location)).fetchone()

            if existing is None:

                cursor = conn.execute("""
                    INSERT INTO ChargingStations
                    (adminID, stationName, location,
                     latitude, longitude, status)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    admin_id, name, location,
                    latitude, longitude, "Active"
                ))

                station_id = cursor.lastrowid

                # Add two chargers to each station
                conn.executemany("""
                    INSERT INTO Chargers
                    (stationID, connectorType, chargingType,
                     pricePerKWh, status)
                    VALUES (?, ?, ?, ?, ?)
                """, [
                    (station_id, "Type 2", "AC", 0.75, "Available"),
                    (station_id, "CCS2", "DC", 1.20, "Available")
                ])

        conn.commit()
        print("Sample data inserted successfully!")

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    seed_data()
