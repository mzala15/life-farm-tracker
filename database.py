
# ==========================================
# LIFE & FARM MANAGEMENT TRACKER
# DATABASE MANAGEMENT
# ==========================================

# INPUT: Import required libraries
import sqlite3
from pathlib import Path

# Locate the project folder
BASE_DIR = Path(__file__).resolve().parent

# Specify where the database will be stored
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "tracker.db"


# PROCESSING: Create a database connection
def get_connection():

    # Create the data folder if it does not exist
    DATA_DIR.mkdir(exist_ok=True)

    # Connect to SQLite database
    conn = sqlite3.connect(DB_PATH)

    # Allow us to access database columns by name
    conn.row_factory = sqlite3.Row

    # Enable relationships between database tables
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


# Create all database tables
def init_db():

    conn = get_connection()

    try:
        conn.executescript("""

        -- 1. DAILY HABITS
        CREATE TABLE IF NOT EXISTS habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_name TEXT NOT NULL,
            target_frequency TEXT DEFAULT 'Daily',
            active INTEGER DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS habit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id INTEGER NOT NULL,
            log_date TEXT NOT NULL,
            completed INTEGER DEFAULT 0,
            notes TEXT,
            UNIQUE(habit_id, log_date),
            FOREIGN KEY (habit_id) REFERENCES habits(id)
        );


        -- 2. FINANCE
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_date TEXT NOT NULL,
            transaction_type TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            amount REAL NOT NULL CHECK(amount > 0),
            currency TEXT NOT NULL CHECK(currency IN ('USD', 'ZWG'))
        );


        -- 3. FUEL USAGE
        CREATE TABLE IF NOT EXISTS fuel_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fill_date TEXT NOT NULL,
            vehicle TEXT NOT NULL,
            litres REAL NOT NULL CHECK(litres > 0),
            price_per_litre REAL NOT NULL,
            total_cost REAL NOT NULL,
            currency TEXT NOT NULL CHECK(currency IN ('USD', 'ZWG')),
            odometer REAL,
            notes TEXT
        );

        CREATE TABLE IF NOT EXISTS rabbits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rabbit_name TEXT,
            breed TEXT NOT NULL,
            sex TEXT NOT NULL,
            birth_date TEXT,
            acquired_date TEXT,
            weight_kg REAL,
            purchase_price REAL DEFAULT 0,
            currency TEXT DEFAULT 'USD',
            status TEXT DEFAULT 'Active',
            mother_id INTEGER,
            father_id INTEGER,
            notes TEXT,
            FOREIGN KEY (mother_id) REFERENCES rabbits(id),
            FOREIGN KEY (father_id) REFERENCES rabbits(id)
        );
        
        CREATE TABLE IF NOT EXISTS rabbit_weight_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rabbit_id INTEGER NOT NULL,
            weighing_date TEXT NOT NULL,
            weight_kg REAL NOT NULL CHECK(weight_kg > 0),
            notes TEXT,
            FOREIGN KEY (rabbit_id) REFERENCES rabbits(id)
        );

        CREATE TABLE IF NOT EXISTS rabbit_breeding (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doe_id INTEGER NOT NULL,
            buck_id INTEGER NOT NULL,
            mating_date TEXT NOT NULL,
            expected_kindling_date TEXT,
            actual_kindling_date TEXT,
            status TEXT DEFAULT 'Mated',
            notes TEXT,
            FOREIGN KEY (doe_id) REFERENCES rabbits(id),
            FOREIGN KEY (buck_id) REFERENCES rabbits(id)
        );

        CREATE TABLE IF NOT EXISTS rabbit_litters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            breeding_id INTEGER,
            mother_id INTEGER NOT NULL,
            father_id INTEGER NOT NULL,
            birth_date TEXT NOT NULL,
            total_born INTEGER NOT NULL,
            live_kits INTEGER NOT NULL,
            stillborn INTEGER NOT NULL DEFAULT 0,
            notes TEXT,
            FOREIGN KEY (breeding_id) REFERENCES rabbit_breeding(id),
            FOREIGN KEY (mother_id) REFERENCES rabbits(id),
            FOREIGN KEY (father_id) REFERENCES rabbits(id)
        );
        -- RABBIT MORTALITY RECORDS
        CREATE TABLE IF NOT EXISTS rabbit_mortality (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rabbit_id INTEGER NOT NULL,
            death_date TEXT NOT NULL,
            cause_of_death TEXT NOT NULL,
            notes TEXT,
            FOREIGN KEY (rabbit_id) REFERENCES rabbits(id)
        );


        -- 4. RABBIT INVENTORY MOVEMENTS
        CREATE TABLE IF NOT EXISTS rabbit_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movement_date TEXT NOT NULL,
            movement_type TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            unit_price REAL,
            currency TEXT,
            notes TEXT
        );


        -- 5. CHICKEN INVENTORY MOVEMENTS
        CREATE TABLE IF NOT EXISTS chicken_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movement_date TEXT NOT NULL,
            movement_type TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            unit_price REAL,
            currency TEXT,
            notes TEXT
        );


        -- 6. EGG PRODUCTION
        CREATE TABLE IF NOT EXISTS egg_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            record_date TEXT NOT NULL,
            eggs_collected INTEGER NOT NULL DEFAULT 0,
            eggs_broken INTEGER NOT NULL DEFAULT 0,
            eggs_sold INTEGER NOT NULL DEFAULT 0,
            notes TEXT
        );


        -- 7. READING SCHEDULE
        CREATE TABLE IF NOT EXISTS reading_books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT,
            total_pages INTEGER NOT NULL,
            start_date TEXT,
            target_date TEXT,
            status TEXT DEFAULT 'Not Started'
        );

        CREATE TABLE IF NOT EXISTS reading_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            session_date TEXT NOT NULL,
            pages_read INTEGER NOT NULL,
            minutes_read INTEGER DEFAULT 0,
            notes TEXT,
            FOREIGN KEY (book_id) REFERENCES reading_books(id)
        );

        CREATE TABLE IF NOT EXISTS rabbits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rabbit_code TEXT UNIQUE,
            breed TEXT NOT NULL,
            sex TEXT NOT NULL,
            birth_date TEXT,
            acquisition_date TEXT,
            acquisition_type TEXT,
            status TEXT DEFAULT 'Active',
            rabbit_group TEXT DEFAULT 'Grower',
            purchase_price REAL DEFAULT 0,
            currency TEXT DEFAULT 'USD',
            notes TEXT
        );

        CREATE TABLE IF NOT EXISTS rabbit_breeding (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            buck_id INTEGER NOT NULL,
            doe_id INTEGER NOT NULL,
            mating_date TEXT NOT NULL,
            expected_kindling_date TEXT,
            actual_kindling_date TEXT,
            kits_born INTEGER DEFAULT 0,
            breeding_status TEXT DEFAULT 'Pending',
            notes TEXT,
            FOREIGN KEY (buck_id) REFERENCES rabbits(id),
            FOREIGN KEY (doe_id) REFERENCES rabbits(id)
        );

        CREATE TABLE IF NOT EXISTS rabbit_weights (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rabbit_id INTEGER NOT NULL,
            weight_date TEXT NOT NULL,
            weight_kg REAL NOT NULL,
            notes TEXT,
            FOREIGN KEY (rabbit_id) REFERENCES rabbits(id)
        );

        """)


        existing_columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(rabbits)"
            )
        }
                # --------------------------------------
        # Upgrade the existing rabbits table
        # --------------------------------------

        existing_columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(rabbits)"
            )
        }

        rabbit_columns = {
            "rabbit_name": "TEXT",
            "breed": "TEXT",
            "sex": "TEXT",
            "birth_date": "TEXT",
            "acquired_date": "TEXT",
            "weight_kg": "REAL",
            "purchase_price": "REAL DEFAULT 0",
            "currency": "TEXT DEFAULT 'USD'",
            "status": "TEXT DEFAULT 'Active'",
            "mother_id": "INTEGER",
            "father_id": "INTEGER",
            "notes": "TEXT"
        }

        for column, definition in rabbit_columns.items():
            if column not in existing_columns:
                conn.execute(
                    f"ALTER TABLE rabbits ADD COLUMN "
                    f"{column} {definition}"
                )

        # --------------------------------------
        # Upgrade rabbit breeding table
        # --------------------------------------

        breeding_columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(rabbit_breeding)"
            )
        }

        breeding_upgrades = {
            "status": "TEXT DEFAULT 'Mated'",
            "expected_kindling_date": "TEXT",
            "actual_kindling_date": "TEXT",
            "notes": "TEXT"
        }

        for column, definition in breeding_upgrades.items():
            if column not in breeding_columns:
                conn.execute(
                    f"ALTER TABLE rabbit_breeding ADD COLUMN "
                    f"{column} {definition}"
                )

        conn.commit()

    finally:
        conn.close()



# OUTPUT: Confirm database creation
if __name__ == "__main__":

    init_db()

    print("Database created successfully!")
    print(f"Database location: {DB_PATH}")
