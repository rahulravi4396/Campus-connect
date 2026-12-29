import unittest
from unittest.mock import Mock

import app


class SupabaseResult:
    def __init__(self, data):
        self.data = data


class TableMock:
    def __init__(self, data):
        self.data = data

    def select(self, _columns):
        return self

    def limit(self, _count):
        return self

    def execute(self):
        return SupabaseResult(self.data)


class SupabaseMock:
    def __init__(self, data):
        self.data = data

    def table(self, _name):
        return TableMock(self.data)


class AppTestCase(unittest.TestCase):
    def setUp(self):
        self.original_supabase = app.supabase
        app.supabase = SupabaseMock([{"email": "student@example.com"}])
        self.client = app.app.test_client()

    def tearDown(self):
        app.supabase = self.original_supabase

    def test_displays_user_email_in_browser_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"student@example.com", response.data)

    def test_displays_empty_state(self):
        app.supabase = SupabaseMock([])
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"No users found in the Supabase", response.data)
        self.assertIn(b"Table Editor", response.data)

    def test_missing_email_is_rendered_safely(self):
        app.supabase = SupabaseMock([{"email": "<script>alert(1)</script>"}])
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"&lt;script&gt;", response.data)
        self.assertNotIn(b"<script>alert(1)</script>", response.data)

    def test_health_endpoint(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})


if __name__ == "__main__":
    unittest.main()
