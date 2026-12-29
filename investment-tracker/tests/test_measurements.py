"""Prove that a metric reading can only be recorded once the investment is approved.

A reading on a draft would stop the owner deleting that draft, because a metric with
readings cannot be deleted. These tests check both the page and the server.

Run from the top folder of the project:  python -m unittest -v
"""
import unittest
from unittest import mock

import db
from app import app
from tests.helpers import DAY, DatabaseTestCase

RECORD_BUTTON = "Record measurement</button>"
NOT_YET = "Measurements can only be recorded once the investment is approved."


class TestMeasurementsNeedApproval(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        self.pmo_id = self.add_user("Portfolio Person", "pmo@example.com", "pmo")
        self.reader_id = self.add_user("Read Only", "reader@example.com", "leadership")
        self.metric_id = self.conn.execute(
            "INSERT INTO metrics (investment_id, name, unit, direction, baseline, target, target_date, owner_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (self.investment_id, "Processing time", "hours", "lower", 12, 4, "2028-06-30", self.owner_id),
        ).lastrowid
        self.conn.commit()
        # Point the app at the temporary database for this test only.
        patch = mock.patch.object(db, "DB_PATH", self.db_path)
        patch.start()
        self.addCleanup(patch.stop)

    def set_status(self, status):
        self.conn.execute(
            "UPDATE investments SET status = ?, strategic_tags = ? WHERE id = ?",
            (status, "Climate Action Plan", self.investment_id),
        )
        self.conn.commit()

    def signed_in_as(self, user_id):
        client = app.test_client()
        with client.session_transaction() as session:
            session["user_id"] = user_id
        return client

    def page(self, user_id):
        response = self.signed_in_as(user_id).get(f"/investments/{self.investment_id}/realisation")
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def send_reading(self, user_id):
        """Send a reading straight to the server and return the page shown afterwards."""
        response = self.signed_in_as(user_id).post(
            f"/investments/{self.investment_id}/realisation/measurement",
            data={"metric_id": self.metric_id, "date": DAY, "value": "8.5"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def readings(self):
        return self.count("SELECT COUNT(*) FROM measurements")

    def test_form_is_hidden_until_the_investment_is_approved(self):
        for status in ("Draft", "In approval", "Returned for rework", "Rejected", "Cancelled"):
            self.set_status(status)
            for user_id in (self.owner_id, self.pmo_id):
                with self.subTest(status=status, user_id=user_id):
                    self.assertNotIn(RECORD_BUTTON, self.page(user_id))

    def test_server_refuses_a_reading_until_the_investment_is_approved(self):
        for status in ("Draft", "In approval", "Returned for rework", "Rejected", "Cancelled"):
            self.set_status(status)
            with self.subTest(status=status):
                self.assertIn(NOT_YET, self.send_reading(self.pmo_id))
                self.assertEqual(self.readings(), 0)

    def test_owner_can_delete_a_draft_after_a_refused_reading(self):
        self.send_reading(self.pmo_id)
        db.delete_investment(self.conn, self.investment_id)
        self.assertIsNone(db.get_investment(self.conn, self.investment_id))

    def test_owner_and_portfolio_team_can_record_a_reading_once_approved(self):
        self.set_status("Approved")
        for user_id in (self.owner_id, self.pmo_id):
            with self.subTest(user_id=user_id):
                self.conn.execute("DELETE FROM measurements")
                self.conn.commit()
                self.assertIn(RECORD_BUTTON, self.page(user_id))
                self.assertIn("Measurement recorded.", self.send_reading(user_id))
                self.assertEqual(self.readings(), 1)

    def test_read_only_user_cannot_record_a_reading_even_once_approved(self):
        self.set_status("Approved")
        self.assertNotIn(RECORD_BUTTON, self.page(self.reader_id))
        self.assertIn("You do not have permission", self.send_reading(self.reader_id))
        self.assertEqual(self.readings(), 0)


if __name__ == "__main__":
    unittest.main()
