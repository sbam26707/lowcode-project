"""Shared set-up for the tests: a brand-new temporary database for every test."""
import os
import tempfile
import unittest

import db

SCHEMA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "schema")
DAY = "2026-12-29"


def schema_files():
    """The files in schema/, in number order (001, 002, ...)."""
    names = [n for n in os.listdir(SCHEMA_DIR) if n.endswith(".sql")]
    names.sort(key=lambda n: int(n.split("_")[0]))
    return [os.path.join(SCHEMA_DIR, n) for n in names]


class DatabaseTestCase(unittest.TestCase):
    """Gives each test its own database holding one owner and one draft investment.

    The database is in a temporary folder that is removed afterwards, so app.db is never used.
    """

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db_path = os.path.join(folder.name, "test.db")
        self.conn = self.open_database()
        for path in schema_files():
            with open(path, encoding="utf-8") as handle:
                self.conn.executescript(handle.read())
        self.owner_id = self.add_user("Test Owner", "owner@example.com", "owner")
        self.investment_id = db.create_investment(self.conn, "Test Investment", self.owner_id, "", DAY)
        self.conn.commit()

    def open_database(self):
        """Open the temporary database the same way the app does."""
        conn = db.get_connection(self.db_path)
        self.addCleanup(conn.close)  # Windows cannot remove the folder while the file is open
        return conn

    def add_user(self, name, email, grp):
        return self.conn.execute(
            "INSERT INTO users (name, title, email, password_hash, grp) VALUES (?, ?, ?, ?, ?)",
            (name, "Test title", email, "not-a-real-hash", grp),
        ).lastrowid

    def delete_draft(self):
        """Delete the test investment as its owner."""
        owner = self.conn.execute("SELECT * FROM users WHERE id = ?", (self.owner_id,)).fetchone()
        return db.delete_investment(self.conn, self.investment_id, owner, DAY + " 11:00:00")

    def count(self, sql, args=()):
        return self.conn.execute(sql, args).fetchone()[0]
