import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as flask_app
from database.init_db import init_db, DB_PATH


class LostAndFoundTestCase(unittest.TestCase):
    def setUp(self):
        flask_app.app.config["TESTING"] = True
        self.client = flask_app.app.test_client()
        init_db(seed_demo_data=True)

    def login(self, email, password):
        return self.client.post(
            "/login",
            data={"email": email, "password": password},
            follow_redirects=True,
        )

    def logout(self):
        return self.client.get("/logout", follow_redirects=True)

    def test_01_home_and_browse_pages(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"University Lost &amp; Found Management System", res.data)

        res = self.client.get("/items")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Silver HP Laptop Charger", res.data)

    def test_02_registration_and_login(self):
        # Register new student
        res = self.client.post(
            "/register",
            data={
                "full_name": "Test Student",
                "student_id": "20249999",
                "email": "teststudent@university.edu",
                "password": "password123",
                "confirm_password": "password123",
            },
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Registration successful", res.data)

        # Duplicate email fails
        res = self.client.post(
            "/register",
            data={
                "full_name": "Test Student 2",
                "student_id": "20249998",
                "email": "teststudent@university.edu",
                "password": "password123",
                "confirm_password": "password123",
            },
            follow_redirects=True,
        )
        self.assertIn(b"already exists", res.data)

        # Invalid login
        res = self.login("teststudent@university.edu", "wrongpass")
        self.assertIn(b"Invalid email or password", res.data)

        # Valid login
        res = self.login("teststudent@university.edu", "password123")
        self.assertIn(b"Student Dashboard", res.data)

    def test_03_student_cannot_access_admin(self):
        self.login("student@university.edu", "student123")
        res = self.client.get("/admin", follow_redirects=True)
        self.assertIn(b"Access denied", res.data)

    def test_04_report_search_and_claim_workflow(self):
        self.login("student@university.edu", "student123")

        # Report Lost item
        res = self.client.post(
            "/report/lost",
            data={
                "item_name": "Red Water Bottle",
                "category": "Other",
                "location": "Sports Complex",
                "item_date": "2026-12-10",
                "description": "Stainless steel red bottle with university sticker.",
            },
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Red Water Bottle", res.data)

        # Search and filter
        res = self.client.get("/items?q=Water+Bottle&type=Lost")
        self.assertIn(b"Red Water Bottle", res.data)

        # Report Found item
        res = self.client.post(
            "/report/found",
            data={
                "item_name": "Wireless Mouse",
                "category": "Electronics",
                "location": "Lecture Hall 2",
                "item_date": "2026-12-10",
                "description": "Logitech black wireless mouse found on desk 4.",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Wireless Mouse", res.data)

        # Submit claim on item #1 (Silver HP Laptop Charger - Found, Open)
        res = self.client.post(
            "/items/1/claim",
            data={"proof_description": "It has my blue velcro strap and a small dent on the plug."},
            follow_redirects=True,
        )
        self.assertIn(b"Your claim has been submitted", res.data)

        # Missing item returns 404
        res = self.client.get("/items/99999")
        self.assertEqual(res.status_code, 404)

    def test_05_admin_review_and_manage_workflow(self):
        self.login("admin@university.edu", "admin123")
        res = self.client.get("/admin")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Administrator Dashboard", res.data)

        res = self.client.get("/admin/items")
        self.assertEqual(res.status_code, 200)

        res = self.client.get("/admin/claims")
        self.assertEqual(res.status_code, 200)

        # Approve claim #1
        res = self.client.post(
            "/admin/claims/1/review",
            data={"decision": "Approved", "admin_notes": "Verified ID at desk."},
            follow_redirects=True,
        )
        self.assertIn(b"has been approved", res.data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
