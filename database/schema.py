
import sqlite3
from connection import get_connection


def create_tables():
    """
    Create all database tables and indexes.
    """

    conn = None

    try:
        # Get database connection
        conn = get_connection()

        # 1. Create Donors table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS Donors (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                name TEXT NOT NULL,

                blood_type TEXT NOT NULL
                    CHECK (blood_type IN (
                        'A+', 'A-',
                        'B+', 'B-',
                        'AB+', 'AB-',
                        'O+', 'O-'
                    )),

                last_donation TEXT
                    CHECK (
                        last_donation IS NULL
                        OR (
                            date(last_donation, '+0 days') IS NOT NULL
                            AND date(last_donation, '+0 days') = last_donation
                        )
                    ),

                phone TEXT NOT NULL UNIQUE

            )
        """)

        # 2. Create Blood_Units table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS Blood_Units (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                donor_id INTEGER NOT NULL,

                blood_type TEXT NOT NULL
                    CHECK (blood_type IN (
                        'A+', 'A-',
                        'B+', 'B-',
                        'AB+', 'AB-',
                        'O+', 'O-'
                    )),

                collected TEXT NOT NULL
                    CHECK (
                        date(collected, '+0 days') IS NOT NULL
                        AND date(collected, '+0 days') = collected
                    ),

                expires TEXT NOT NULL
                    CHECK (
                        date(expires, '+0 days') IS NOT NULL
                        AND date(expires, '+0 days') = expires
                    ),

                barcode TEXT NOT NULL UNIQUE,

                FOREIGN KEY (donor_id)
                    REFERENCES Donors(id)
                    ON DELETE RESTRICT,

                CHECK (
                    date(expires, '+0 days') >
                    date(collected, '+0 days')
                )

            )
        """)

        # 3. Create Requests table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS Requests (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                hospital TEXT NOT NULL,

                blood_type TEXT NOT NULL
                    CHECK (blood_type IN (
                        'A+', 'A-',
                        'B+', 'B-',
                        'AB+', 'AB-',
                        'O+', 'O-'
                    )),

                units INTEGER NOT NULL
                    CHECK (units > 0),

                status TEXT NOT NULL
                    CHECK (status IN (
                        'Pending',
                        'Approved',
                        'Completed',
                        'Rejected',
                        'Cancelled'
                    )),

                urgent INTEGER NOT NULL
                    CHECK (urgent IN (0, 1))

            )
        """)

        # 4. Create indexes for faster searching
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_blood_units_blood_type
            ON Blood_Units(blood_type)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_blood_units_expires
            ON Blood_Units(expires)
        """)

        # Save all changes
        conn.commit()

        print("Database tables created successfully!")
        print("Indexes created successfully!")

    except sqlite3.Error as error:

        if conn is not None:
            conn.rollback()

        raise RuntimeError(
            f"Database creation failed: {error}"
        ) from error

    finally:

        # Always close the connection
        if conn is not None:
            conn.close()


# =========================================
# Test create_tables()
# =========================================

if __name__ == "__main__":

    try:

        create_tables()

        # Verify that all three tables exist
        conn = get_connection()

        tables = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name IN (
                'Donors',
                'Blood_Units',
                'Requests'
            )
            ORDER BY name
        """).fetchall()

        print("\nDatabase Verification:")

        for table in tables:
            print(f"[OK] {table['name']}")

        print(f"\nTotal Tables Created: {len(tables)}")

        if len(tables) == 3:
            print("All tables verified successfully!")
        else:
            print("Warning: Some tables are missing!")

        conn.close()

    except (sqlite3.Error, RuntimeError) as error:
        print(f"Error: {error}")
