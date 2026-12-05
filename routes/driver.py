from flask import redirect, url_for, session, flash
import sqlite3
from flask import Blueprint, render_template, request
from routes.auth import role_required
from database import get_db_connection

driver = Blueprint("driver", __name__)


@driver.route("/driver/stations")
@role_required("Driver")
def stations():

    search = request.args.get("search", "").strip()
    connector = request.args.get("connector", "")
    charging_type = request.args.get("charging_type", "")
    status = request.args.get("status", "")

    conn = get_db_connection()

    query = """
        SELECT ChargingStations.stationID,
               ChargingStations.stationName,
               ChargingStations.location,
               Chargers.chargerID,
               Chargers.connectorType,
               Chargers.chargingType,
               Chargers.pricePerKWh,
               Chargers.status
        FROM ChargingStations
        JOIN Chargers
        ON ChargingStations.stationID = Chargers.stationID
        WHERE ChargingStations.status = 'Active'
    """

    params = []

    if search:
        query += """
            AND (stationName LIKE ? OR location LIKE ?)
        """
        params.extend([f"%{search}%", f"%{search}%"])

    if connector:
        query += " AND Chargers.connectorType = ?"
        params.append(connector)

    if charging_type:
        query += " AND Chargers.chargingType = ?"
        params.append(charging_type)

    if status:
        query += " AND Chargers.status = ?"
        params.append(status)

    try:
        stations = conn.execute(query, params).fetchall()

        connectors = conn.execute("""
            SELECT DISTINCT connectorType
            FROM Chargers
            ORDER BY connectorType
        """).fetchall()

    finally:
        conn.close()

    return render_template(
        "driver_stations.html",
        stations=stations,
        connectors=connectors,
        search=search,
        connector=connector,
        charging_type=charging_type,
        status=status
    )

@driver.route("/driver/stations/<int:station_id>")
@role_required("Driver")
def station_details(station_id):

    conn = get_db_connection()

    try:
        station = conn.execute("""
            SELECT * FROM ChargingStations
            WHERE stationID = ? AND status = 'Active'
        """, (station_id,)).fetchone()

        chargers = conn.execute("""
            SELECT * FROM Chargers
            WHERE stationID = ?
        """, (station_id,)).fetchall()

    finally:
        conn.close()

    if station is None:
        from flask import abort
        abort(404)

    return render_template(
        "station_details.html",
        station=station,
        chargers=chargers
    )
@driver.route("/driver/vehicles", methods=["GET", "POST"])
@role_required("Driver")
def vehicles():

    driver_id = session["user_id"]
    conn = get_db_connection()

    try:
        if request.method == "POST":

            plate = request.form.get("plateNumber", "").strip().upper()
            connector = request.form.get("connectorType", "")

            try:
                capacity = float(request.form.get("batteryCapacity", ""))
            except ValueError:
                capacity = 0

            if not plate or connector not in ["Type 2", "CCS2", "CHAdeMO", "Type 1"] or not 0 < capacity < float("inf"):
                flash("Please enter valid vehicle details.", "error")
            else:
                try:
                    conn.execute("""
                        INSERT INTO Vehicles
                        (driverID, plateNumber, connectorType, batteryCapacity)
                        VALUES (?, ?, ?, ?)
                    """, (driver_id, plate, connector, capacity))

                    conn.commit()
                    flash("Vehicle added successfully!", "success")

                except sqlite3.IntegrityError:
                    conn.rollback()
                    flash("Plate number already exists.", "error")

            return redirect(url_for("driver.vehicles"))

        vehicles = conn.execute("""
            SELECT * FROM Vehicles
            WHERE driverID = ?
        """, (driver_id,)).fetchall()

    finally:
        conn.close()

    return render_template(
        "driver_vehicles.html",
        vehicles=vehicles
    )


@driver.route("/driver/vehicles/delete/<int:vehicle_id>", methods=["POST"])
@role_required("Driver")
def delete_vehicle(vehicle_id):

    conn = get_db_connection()

    try:
        result = conn.execute("""
            DELETE FROM Vehicles
            WHERE vehicleID = ? AND driverID = ?
        """, (vehicle_id, session["user_id"]))

        conn.commit()

        if result.rowcount:
            flash("Vehicle deleted successfully!", "success")
        else:
            flash("Vehicle not found.", "error")

    finally:
        conn.close()

    return redirect(url_for("driver.vehicles"))
@driver.route("/driver/vehicles/edit/<int:vehicle_id>", methods=["GET", "POST"])
@role_required("Driver")
def edit_vehicle(vehicle_id):

    conn = get_db_connection()
    driver_id = session["user_id"]

    try:
        vehicle = conn.execute("""
            SELECT * FROM Vehicles
            WHERE vehicleID = ? AND driverID = ?
        """, (vehicle_id, driver_id)).fetchone()

        if vehicle is None:
            flash("Vehicle not found.", "error")
            return redirect(url_for("driver.vehicles"))

        if request.method == "POST":

            plate = request.form.get("plateNumber", "").strip().upper()
            connector = request.form.get("connectorType", "")

            try:
                capacity = float(request.form.get("batteryCapacity", ""))
            except ValueError:
                capacity = 0

            if not plate or connector not in ["Type 2", "CCS2", "CHAdeMO", "Type 1"] or not 0 < capacity < float("inf"):
                flash("Please enter valid vehicle details.", "error")
                return render_template("edit_vehicle.html", vehicle=vehicle)

            try:
                conn.execute("""
                    UPDATE Vehicles
                    SET plateNumber = ?,
                        connectorType = ?,
                        batteryCapacity = ?
                    WHERE vehicleID = ? AND driverID = ?
                """, (plate, connector, capacity, vehicle_id, driver_id))

                conn.commit()
                flash("Vehicle updated successfully!", "success")

                return redirect(url_for("driver.vehicles"))

            except sqlite3.IntegrityError:
                conn.rollback()
                flash("Plate number already exists.", "error")

        return render_template("edit_vehicle.html", vehicle=vehicle)

    finally:
        conn.close()
@driver.route("/driver/profile", methods=["GET", "POST"])
@role_required("Driver")
def profile():

    conn = get_db_connection()
    driver_id = session["user_id"]

    try:
        if request.method == "POST":

            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            phone = request.form.get("phoneNumber", "").strip()

            if not name or not email or "@" not in email:
                flash("Please enter valid information.", "error")
            else:
                try:
                    conn.execute("""
                        UPDATE Users
                        SET name = ?, email = ?, phoneNumber = ?
                        WHERE userID = ?
                    """, (name, email, phone, driver_id))

                    conn.commit()
                    session["name"] = name

                    flash("Profile updated successfully!", "success")

                    return redirect(url_for("driver.profile"))

                except sqlite3.IntegrityError:
                    conn.rollback()
                    flash("Email is already registered.", "error")

        user = conn.execute("""
            SELECT name, email, phoneNumber
            FROM Users
            WHERE userID = ?
        """, (driver_id,)).fetchone()

        return render_template("driver_profile.html", user=user)

    finally:
        conn.close()

@driver.route("/driver/map")
@role_required("Driver")
def station_map():
    conn = get_db_connection()

    try:
        stations = conn.execute("""
            SELECT stationID, stationName, location,
                   latitude, longitude, status
            FROM ChargingStations
            WHERE status = 'Active'
            AND latitude IS NOT NULL
            AND longitude IS NOT NULL
        """).fetchall()

        return render_template(
            "driver_map.html",
            stations=[dict(station) for station in stations]
        )

    finally:
        conn.close()