
CREATE TABLE IF NOT EXISTS Users (
    userID INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
    passwordHash TEXT NOT NULL,
    phoneNumber TEXT,
    role TEXT NOT NULL CHECK (role IN ('Driver', 'Administrator')),
    paymentType TEXT,
    isActive INTEGER NOT NULL DEFAULT 1 CHECK (isActive IN (0, 1))
);

CREATE TABLE IF NOT EXISTS Vehicles (
    vehicleID INTEGER PRIMARY KEY AUTOINCREMENT,
    driverID INTEGER NOT NULL,
    plateNumber TEXT NOT NULL UNIQUE,
    connectorType TEXT NOT NULL,
    batteryCapacity REAL NOT NULL CHECK (batteryCapacity > 0),
    FOREIGN KEY (driverID) REFERENCES Users(userID)
);

CREATE TABLE IF NOT EXISTS ChargingStations (
    stationID INTEGER PRIMARY KEY AUTOINCREMENT,
    adminID INTEGER NOT NULL,
    stationName TEXT NOT NULL,
    location TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    status TEXT NOT NULL DEFAULT 'Active'
        CHECK (status IN ('Active', 'Inactive')),
    FOREIGN KEY (adminID) REFERENCES Users(userID)
);

CREATE TABLE IF NOT EXISTS Chargers (
    chargerID INTEGER PRIMARY KEY AUTOINCREMENT,
    stationID INTEGER NOT NULL,
    connectorType TEXT NOT NULL,
    chargingType TEXT NOT NULL CHECK (chargingType IN ('AC', 'DC')),
    pricePerKWh REAL NOT NULL CHECK (pricePerKWh >= 0),
    status TEXT NOT NULL DEFAULT 'Available'
        CHECK (status IN ('Available', 'Occupied', 'Reserved', 'Out of Service')),
    FOREIGN KEY (stationID) REFERENCES ChargingStations(stationID)
);

CREATE TABLE IF NOT EXISTS Reservations (
    reservationID INTEGER PRIMARY KEY AUTOINCREMENT,
    driverID INTEGER NOT NULL,
    chargerID INTEGER NOT NULL,
    startTime TEXT NOT NULL,
    endTime TEXT NOT NULL,
    checkInTime TEXT,
    status TEXT NOT NULL DEFAULT 'Confirmed'
        CHECK (status IN ('Confirmed', 'Checked In', 'Cancelled', 'Expired', 'Completed')),
    CHECK (endTime > startTime),
    FOREIGN KEY (driverID) REFERENCES Users(userID),
    FOREIGN KEY (chargerID) REFERENCES Chargers(chargerID)
);

CREATE TABLE IF NOT EXISTS ChargingSessions (
    sessionID INTEGER PRIMARY KEY AUTOINCREMENT,
    reservationID INTEGER NOT NULL UNIQUE,
    startTime TEXT NOT NULL,
    endTime TEXT,
    energyConsumed REAL NOT NULL DEFAULT 0 CHECK (energyConsumed >= 0),
    totalCost REAL NOT NULL DEFAULT 0 CHECK (totalCost >= 0),
    status TEXT NOT NULL DEFAULT 'In Progress'
        CHECK (status IN ('In Progress', 'Completed')),
    FOREIGN KEY (reservationID) REFERENCES Reservations(reservationID)
);

CREATE TABLE IF NOT EXISTS Payments (
    paymentID INTEGER PRIMARY KEY AUTOINCREMENT,
    sessionID INTEGER NOT NULL UNIQUE,
    amount REAL NOT NULL CHECK (amount >= 0),
    paymentStatus TEXT NOT NULL DEFAULT 'Pending'
        CHECK (paymentStatus IN ('Pending', 'Successful', 'Failed')),
    paymentDate TEXT,
    paymentMethod TEXT NOT NULL,
    FOREIGN KEY (sessionID) REFERENCES ChargingSessions(sessionID)
);

CREATE TABLE IF NOT EXISTS UsageReports (
    reportID INTEGER PRIMARY KEY AUTOINCREMENT,
    adminID INTEGER NOT NULL,
    generatedDate TEXT NOT NULL,
    reportType TEXT NOT NULL
        CHECK (reportType IN ('Daily', 'Weekly', 'Monthly')),
    FOREIGN KEY (adminID) REFERENCES Users(userID)
);
