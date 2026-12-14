import os
import sqlite3
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "database.db")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(seed_demo_data=True):
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            student_id TEXT,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student' CHECK(role IN ('student', 'admin')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS items (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            location TEXT NOT NULL,
            item_date TEXT NOT NULL,
            image_path TEXT,
            report_type TEXT NOT NULL CHECK(report_type IN ('Lost', 'Found')),
            status TEXT NOT NULL DEFAULT 'Open' CHECK(status IN ('Open', 'Claimed', 'Returned', 'Closed')),
            user_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS claims (
            claim_id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            proof_description TEXT NOT NULL,
            submission_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Approved', 'Rejected')),
            admin_notes TEXT,
            FOREIGN KEY (item_id) REFERENCES items (item_id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
        );
        """
    )

    if seed_demo_data:
        existing_admin = cursor.execute(
            "SELECT user_id FROM users WHERE email = ?", ("admin@university.edu",)
        ).fetchone()
        if not existing_admin:
            cursor.execute(
                """
                INSERT INTO users (full_name, email, student_id, password_hash, role)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    "System Administrator",
                    "admin@university.edu",
                    None,
                    generate_password_hash("admin123"),
                    "admin",
                ),
            )

        existing_student = cursor.execute(
            "SELECT user_id FROM users WHERE email = ?", ("student@university.edu",)
        ).fetchone()
        if not existing_student:
            cursor.execute(
                """
                INSERT INTO users (full_name, email, student_id, password_hash, role)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    "Ahmed Hassan",
                    "student@university.edu",
                    "20230145",
                    generate_password_hash("student123"),
                    "student",
                ),
            )
            student_id = cursor.lastrowid

            cursor.execute(
                """
                INSERT INTO users (full_name, email, student_id, password_hash, role)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    "Sara Ali",
                    "sara@university.edu",
                    "20230289",
                    generate_password_hash("student123"),
                    "student",
                ),
            )
            sara_id = cursor.lastrowid

            sample_items = [
                (
                    "Silver HP Laptop Charger",
                    "Electronics",
                    "65W HP USB-C charger with a small blue cable tie wrapped around the cord.",
                    "Main Library - 2nd Floor Study Area",
                    "2026-12-08",
                    None,
                    "Found",
                    "Open",
                    sara_id,
                ),
                (
                    "Black Leather Wallet",
                    "Bags & Accessories",
                    "Slim black leather wallet containing a university ID card and bus pass.",
                    "Engineering Building - Hall B",
                    "2026-12-09",
                    None,
                    "Lost",
                    "Open",
                    student_id,
                ),
                (
                    "Casio fx-991EX Scientific Calculator",
                    "Electronics",
                    "Black Casio scientific calculator with initials written on the back cover.",
                    "Computer Science Lab 3",
                    "2026-12-07",
                    None,
                    "Found",
                    "Open",
                    sara_id,
                ),
                (
                    "Software Engineering Textbook (10th Ed.)",
                    "Books & Notes",
                    "Ian Sommerville Software Engineering 10th Edition with yellow sticky notes.",
                    "Central Cafeteria",
                    "2026-12-06",
                    None,
                    "Lost",
                    "Open",
                    student_id,
                ),
                (
                    "Blue Keychain with 3 Keys",
                    "Keys",
                    "Blue lanyard with three silver keys and a small metal USB flash drive.",
                    "Science Faculty Entrance",
                    "2026-12-05",
                    None,
                    "Found",
                    "Returned",
                    sara_id,
                ),
            ]
            cursor.executemany(
                """
                INSERT INTO items (item_name, category, description, location, item_date, image_path, report_type, status, user_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                sample_items,
            )

            # Seed one pending claim and one approved claim
            found_calc = cursor.execute(
                "SELECT item_id FROM items WHERE item_name LIKE 'Casio%'"
            ).fetchone()
            returned_keys = cursor.execute(
                "SELECT item_id FROM items WHERE item_name LIKE 'Blue Keychain%'"
            ).fetchone()

            if found_calc:
                cursor.execute(
                    """
                    INSERT INTO claims (item_id, user_id, proof_description, status)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        found_calc["item_id"],
                        student_id,
                        "It has my initials 'A.H.' written in silver marker on the back slide cover and a scratch near the solar panel.",
                        "Pending",
                    ),
                )
            if returned_keys:
                cursor.execute(
                    """
                    INSERT INTO claims (item_id, user_id, proof_description, status, admin_notes)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        returned_keys["item_id"],
                        student_id,
                        "Blue university lanyard with a 32GB SanDisk metal USB drive attached.",
                        "Approved",
                        "Verified student ID and key match at the Lost & Found desk.",
                    ),
                )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db(seed_demo_data=True)
    print(f"Database initialized at {DB_PATH}")
