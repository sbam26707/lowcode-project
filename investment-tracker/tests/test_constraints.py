"""Prove that the database rejects bad data, follows the delete rules and keeps good data.

Run from the top folder of the project:  python -m unittest -v
"""
import sqlite3
import unittest

import db
from tests.helpers import DAY, DatabaseTestCase


class TestBadDataIsRejected(DatabaseTestCase):
    def test_unique_rejects_a_second_user_with_the_same_email(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "UNIQUE constraint failed: users.email"):
            self.add_user("Someone Else", "owner@example.com", "finance")

    def test_check_rejects_a_negative_number_of_ftes(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "CHECK constraint failed: .*ftes >= 0"):
            self.conn.execute("INSERT INTO capacity_pool (role, ftes) VALUES (?, ?)", ("Tester", -5))

    def test_not_null_rejects_an_investment_without_a_name(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "NOT NULL constraint failed: investments.name"):
            db.create_investment(self.conn, None, self.owner_id, "", DAY)

    def test_foreign_key_rejects_a_measurement_for_a_metric_that_does_not_exist(self):
        conn = db.get_connection(self.db_path)
        self.addCleanup(conn.close)
        with self.assertRaisesRegex(sqlite3.IntegrityError, "FOREIGN KEY constraint failed"):
            conn.execute("INSERT INTO measurements (metric_id, date, value) VALUES (?, ?, ?)", (999, DAY, 8.5))


class TestDeleteRules(DatabaseTestCase):
    def test_restrict_blocks_deleting_a_metric_that_has_measurements(self):
        metric_id = self.conn.execute(
            "INSERT INTO metrics (investment_id, name, unit, direction, baseline, target, target_date, owner_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (self.investment_id, "Processing time", "hours", "lower", 12, 4, "2028-06-30", self.owner_id),
        ).lastrowid
        self.conn.execute("INSERT INTO measurements (metric_id, date, value) VALUES (?, ?, ?)", (metric_id, DAY, 8.5))

        with self.assertRaisesRegex(sqlite3.IntegrityError, "FOREIGN KEY constraint failed"):
            self.conn.execute("DELETE FROM metrics WHERE id = ?", (metric_id,))

        self.assertEqual(self.count("SELECT COUNT(*) FROM metrics"), 1)
        self.assertEqual(self.count("SELECT COUNT(*) FROM measurements"), 1)

    def test_cascade_deletes_the_costs_of_a_deleted_draft(self):
        self.conn.execute("INSERT INTO costs (investment_id, fy) VALUES (?, ?)", (self.investment_id, 2027))
        self.assertEqual(self.count("SELECT COUNT(*) FROM costs"), 1)

        self.delete_draft()

        self.assertIsNone(db.get_investment(self.conn, self.investment_id))
        self.assertEqual(self.count("SELECT COUNT(*) FROM costs"), 0)

    def test_set_null_keeps_the_audit_entry_of_a_deleted_draft(self):
        self.conn.execute(
            "INSERT INTO audit (ts, user_id, user_name, investment_id, area, field) VALUES (?, ?, ?, ?, ?, ?)",
            (DAY + " 10:00:00", self.owner_id, "Test Owner", self.investment_id, "Investment", "created"),
        )

        self.delete_draft()

        entries = self.conn.execute("SELECT investment_id, field FROM audit WHERE field = 'created'").fetchall()
        self.assertEqual(len(entries), 1)
        self.assertIsNone(entries[0]["investment_id"])
        self.assertEqual(entries[0]["field"], "created")

    def test_deleting_a_draft_records_who_deleted_it_and_keeps_its_name(self):
        self.conn.execute(
            "INSERT INTO audit (ts, user_id, user_name, investment_id, area, field) VALUES (?, ?, ?, ?, ?, ?)",
            (DAY + " 10:00:00", self.owner_id, "Test Owner", self.investment_id, "Investment", "created"),
        )

        self.assertEqual(self.delete_draft(), self.investment_id)

        entry = self.conn.execute("SELECT * FROM audit WHERE field = 'deleted'").fetchone()
        self.assertIsNotNone(entry)
        self.assertEqual(entry["user_id"], self.owner_id)
        self.assertEqual(entry["user_name"], "Test Owner")
        self.assertEqual(entry["ts"], DAY + " 11:00:00")
        self.assertEqual(self.count("SELECT COUNT(*) FROM audit WHERE investment_name = 'Test Investment'"), 2)

    def test_trigger_blocks_deleting_a_submitted_investment(self):
        self.conn.execute(
            "UPDATE investments SET status = 'In approval', current_stage = 1, strategic_tags = ? WHERE id = ?",
            ("Climate Action Plan", self.investment_id),
        )

        with self.assertRaisesRegex(sqlite3.IntegrityError, "Only draft investments can be deleted"):
            self.delete_draft()

        self.assertIsNotNone(db.get_investment(self.conn, self.investment_id))
        self.assertEqual(self.count("SELECT COUNT(*) FROM audit WHERE field = 'deleted'"), 0)


class TestGoodData(DatabaseTestCase):
    def test_a_saved_investment_is_still_there_after_closing_and_reopening_the_file(self):
        new_id = db.create_investment(self.conn, "Payroll Modernisation", self.owner_id, "Replace payroll", DAY)
        self.conn.commit()
        self.conn.close()

        reopened = self.open_database()
        saved = db.get_investment(reopened, new_id)
        self.assertIsNotNone(saved)
        self.assertEqual(saved["name"], "Payroll Modernisation")
        self.assertEqual(saved["description"], "Replace payroll")

    def test_an_id_that_does_not_exist_returns_none(self):
        self.assertIsNone(db.get_investment(self.conn, 999))


if __name__ == "__main__":
    unittest.main()
