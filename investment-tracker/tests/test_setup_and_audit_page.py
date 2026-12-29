"""Prove that the set-up message names the right database file, and that a deleted
draft can still be recognised on the Audit log page.

Run from the top folder of the project:  python -m unittest -v
"""
import os
import tempfile
import unittest
from unittest import mock

import db
import seed
from app import app
from tests.helpers import DatabaseTestCase


class TestSetupMessage(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "other.db")
        patch = mock.patch.object(db, "DB_PATH", self.path)
        patch.start()
        self.addCleanup(patch.stop)

    def test_app_names_the_database_file_it_is_really_using(self):
        response = app.test_client().get("/")
        self.assertEqual(response.status_code, 503)
        self.assertIn(f'python tools/migrate.py "{self.path}"', response.get_data(as_text=True))

    def test_seed_names_the_database_file_it_is_really_using(self):
        with self.assertRaises(SystemExit) as stopped:
            seed.run()
        self.assertIn(f'python tools/migrate.py "{self.path}"', str(stopped.exception))


class TestAuditPage(DatabaseTestCase):
    def test_deleted_draft_is_still_named_on_the_audit_page(self):
        self.delete_draft()
        self.conn.commit()
        with mock.patch.object(db, "DB_PATH", self.db_path):
            html = app.test_client().get("/audit").get_data(as_text=True)
        self.assertIn("<td>Test Investment</td>", html)
        self.assertIn("deleted", html)


class TestSampleUsers(unittest.TestCase):
    def test_sample_emails_use_the_domain_reserved_for_examples(self):
        for name, email, *_ in seed.USERS:
            with self.subTest(name=name):
                self.assertTrue(email.endswith("@example.com"))


if __name__ == "__main__":
    unittest.main()
