from werkzeug.security import generate_password_hash, check_password_hash
from database.init_db import get_db_connection


class User:
    """Base class representing a system user (Student or Administrator)."""

    def __init__(self, user_id, full_name, email, password_hash, role, student_id=None, created_at=None):
        self.user_id = user_id
        self.full_name = full_name
        self.email = email
        self.password_hash = password_hash
        self.role = role
        self.student_id = student_id
        self.created_at = created_at

    @staticmethod
    def register(full_name, email, student_id, password, role="student"):
        conn = get_db_connection()
        try:
            existing = conn.execute("SELECT user_id FROM users WHERE email = ?", (email.lower(),)).fetchone()
            if existing:
                return None, "An account with this email already exists."

            password_hash = generate_password_hash(password)
            cursor = conn.execute(
                """
                INSERT INTO users (full_name, email, student_id, password_hash, role)
                VALUES (?, ?, ?, ?, ?)
                """,
                (full_name.strip(), email.strip().lower(), student_id.strip() if student_id else None, password_hash, role),
            )
            conn.commit()
            return cursor.lastrowid, None
        finally:
            conn.close()

    @staticmethod
    def authenticate(email, password):
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
            if row and check_password_hash(row["password_hash"], password):
                return dict(row)
            return None
        finally:
            conn.close()

    @staticmethod
    def get_by_id(user_id):
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()


class Student(User):
    """Subclass of User representing a university student."""

    def __init__(self, user_id, full_name, email, password_hash, student_id, created_at=None):
        super().__init__(user_id, full_name, email, password_hash, "student", student_id, created_at)


class Administrator(User):
    """Subclass of User representing a Lost & Found system administrator."""

    def __init__(self, user_id, full_name, email, password_hash, created_at=None):
        super().__init__(user_id, full_name, email, password_hash, "admin", None, created_at)

    @staticmethod
    def get_statistics():
        conn = get_db_connection()
        try:
            stats = {
                "total_items": conn.execute("SELECT COUNT(*) FROM items").fetchone()[0],
                "lost_items": conn.execute("SELECT COUNT(*) FROM items WHERE report_type = 'Lost'").fetchone()[0],
                "found_items": conn.execute("SELECT COUNT(*) FROM items WHERE report_type = 'Found'").fetchone()[0],
                "returned_items": conn.execute("SELECT COUNT(*) FROM items WHERE status = 'Returned'").fetchone()[0],
                "pending_claims": conn.execute("SELECT COUNT(*) FROM claims WHERE status = 'Pending'").fetchone()[0],
                "approved_claims": conn.execute("SELECT COUNT(*) FROM claims WHERE status = 'Approved'").fetchone()[0],
                "total_students": conn.execute("SELECT COUNT(*) FROM users WHERE role = 'student'").fetchone()[0],
            }
            return stats
        finally:
            conn.close()


class Item:
    """Represents a lost or found item reported in the system."""

    CATEGORIES = [
        "Electronics",
        "Documents & IDs",
        "Books & Notes",
        "Bags & Accessories",
        "Keys",
        "Clothing",
        "Other",
    ]
    STATUSES = ["Open", "Claimed", "Returned", "Closed"]

    @staticmethod
    def create_report(item_name, category, description, location, item_date, report_type, user_id, image_path=None):
        conn = get_db_connection()
        try:
            cursor = conn.execute(
                """
                INSERT INTO items (item_name, category, description, location, item_date, image_path, report_type, status, user_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'Open', ?)
                """,
                (item_name.strip(), category, description.strip(), location.strip(), item_date, image_path, report_type, user_id),
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    @staticmethod
    def search(query="", category="", report_type="", status=""):
        conn = get_db_connection()
        try:
            sql = """
                SELECT i.*, u.full_name AS reporter_name, u.email AS reporter_email
                FROM items i
                JOIN users u ON i.user_id = u.user_id
                WHERE 1=1
            """
            params = []
            if query:
                sql += " AND (i.item_name LIKE ? OR i.description LIKE ? OR i.location LIKE ?)"
                like_q = f"%{query.strip()}%"
                params.extend([like_q, like_q, like_q])
            if category:
                sql += " AND i.category = ?"
                params.append(category)
            if report_type:
                sql += " AND i.report_type = ?"
                params.append(report_type)
            if status:
                sql += " AND i.status = ?"
                params.append(status)

            sql += " ORDER BY i.created_at DESC, i.item_id DESC"
            rows = conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def get_by_id(item_id):
        conn = get_db_connection()
        try:
            row = conn.execute(
                """
                SELECT i.*, u.full_name AS reporter_name, u.email AS reporter_email, u.student_id AS reporter_student_id
                FROM items i
                JOIN users u ON i.user_id = u.user_id
                WHERE i.item_id = ?
                """,
                (item_id,),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    @staticmethod
    def get_by_user(user_id):
        conn = get_db_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM items WHERE user_id = ? ORDER BY created_at DESC, item_id DESC",
                (user_id,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def update_status(item_id, new_status):
        if new_status not in Item.STATUSES:
            return False
        conn = get_db_connection()
        try:
            cursor = conn.execute("UPDATE items SET status = ? WHERE item_id = ?", (new_status, item_id))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    @staticmethod
    def delete(item_id):
        conn = get_db_connection()
        try:
            cursor = conn.execute("DELETE FROM items WHERE item_id = ?", (item_id,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()


class Claim:
    """Represents an ownership claim submitted by a student for a found item."""

    @staticmethod
    def submit(item_id, user_id, proof_description):
        conn = get_db_connection()
        try:
            item = conn.execute("SELECT * FROM items WHERE item_id = ?", (item_id,)).fetchone()
            if not item:
                return None, "Item not found."
            if item["report_type"] != "Found":
                return None, "Claims can only be submitted for Found items."
            if item["user_id"] == user_id:
                return None, "You cannot submit an ownership claim for an item you reported."
            if item["status"] in ("Returned", "Closed"):
                return None, "This item is no longer open for claims."

            existing = conn.execute(
                "SELECT claim_id FROM claims WHERE item_id = ? AND user_id = ? AND status = 'Pending'",
                (item_id, user_id),
            ).fetchone()
            if existing:
                return None, "You already have a pending claim for this item."

            cursor = conn.execute(
                """
                INSERT INTO claims (item_id, user_id, proof_description, status)
                VALUES (?, ?, ?, 'Pending')
                """,
                (item_id, user_id, proof_description.strip()),
            )
            conn.commit()
            return cursor.lastrowid, None
        finally:
            conn.close()

    @staticmethod
    def get_by_user(user_id):
        conn = get_db_connection()
        try:
            rows = conn.execute(
                """
                SELECT c.*, i.item_name, i.category, i.location, i.status AS item_status
                FROM claims c
                JOIN items i ON c.item_id = i.item_id
                WHERE c.user_id = ?
                ORDER BY c.submission_date DESC, c.claim_id DESC
                """,
                (user_id,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def get_all(status_filter=""):
        conn = get_db_connection()
        try:
            sql = """
                SELECT c.*, i.item_name, i.category, i.location, i.status AS item_status,
                       u.full_name AS student_name, u.email AS student_email, u.student_id
                FROM claims c
                JOIN items i ON c.item_id = i.item_id
                JOIN users u ON c.user_id = u.user_id
                WHERE 1=1
            """
            params = []
            if status_filter:
                sql += " AND c.status = ?"
                params.append(status_filter)
            sql += " ORDER BY CASE WHEN c.status = 'Pending' THEN 0 ELSE 1 END, c.submission_date DESC"
            rows = conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def review(claim_id, decision, admin_notes=""):
        if decision not in ("Approved", "Rejected"):
            return False, "Invalid decision."
        conn = get_db_connection()
        try:
            claim = conn.execute("SELECT * FROM claims WHERE claim_id = ?", (claim_id,)).fetchone()
            if not claim:
                return False, "Claim not found."

            conn.execute(
                "UPDATE claims SET status = ?, admin_notes = ? WHERE claim_id = ?",
                (decision, admin_notes.strip() if admin_notes else None, claim_id),
            )
            if decision == "Approved":
                conn.execute("UPDATE items SET status = 'Returned' WHERE item_id = ?", (claim["item_id"],))
                # Reject any other pending claims for the same item
                conn.execute(
                    "UPDATE claims SET status = 'Rejected', admin_notes = 'Another claim was approved for this item.' WHERE item_id = ? AND claim_id != ? AND status = 'Pending'",
                    (claim["item_id"], claim_id),
                )
            conn.commit()
            return True, None
        finally:
            conn.close()
