"""Prove that the Timeline page really shows the phase forms to the right people.

These tests open the page and read its HTML. Sending data straight to the app is not enough,
because that works even when the form is missing from the page.

Run from the top folder of the project:  python -m unittest -v
"""
import unittest
from unittest import mock

import db
from app import app
from tests.helpers import DatabaseTestCase

ADD_DEFAULTS = "Add default phases</button>"
ADD_PHASE = "Add phase</button>"
SAVE_BUILD = "Save Build</button>"


class TestTimelinePage(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        self.other_owner_id = self.add_user("Other Owner", "other@example.com", "owner")
        self.reader_id = self.add_user("Read Only", "reader@example.com", "leadership")
        self.conn.commit()
        # Point the app at the temporary database for this test only.
        patch = mock.patch.object(db, "DB_PATH", self.db_path)
        patch.start()
        self.addCleanup(patch.stop)

    def add_build_phase(self):
        self.conn.execute(
            "INSERT INTO phases (investment_id, position, name, planned_start, planned_end, "
            "forecast_start, forecast_end) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (self.investment_id, 1, "Build", "2027-01-01", "2027-03-31", "2027-01-01", "2027-03-31"),
        )
        self.conn.commit()

    def timeline_page(self, user_id):
        """Open the Timeline page as this user and return its HTML."""
        client = app.test_client()
        with client.session_transaction() as session:
            session["user_id"] = user_id
        response = client.get(f"/investments/{self.investment_id}/timeline")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("Test Investment", html)
        return html

    def test_owner_of_a_draft_with_no_phases_sees_the_default_phases_form(self):
        html = self.timeline_page(self.owner_id)
        self.assertIn(f'action="/investments/{self.investment_id}/timeline/defaults"', html)
        self.assertIn('name="start_date"', html)
        self.assertIn(ADD_DEFAULTS, html)

    def test_owner_of_a_draft_with_phases_sees_the_add_form_and_save_button(self):
        self.add_build_phase()
        html = self.timeline_page(self.owner_id)
        self.assertIn(f'action="/investments/{self.investment_id}/timeline/add"', html)
        self.assertIn(ADD_PHASE, html)
        self.assertIn(SAVE_BUILD, html)

    def test_people_who_cannot_edit_see_none_of_the_forms(self):
        people = {"another owner": self.other_owner_id, "a read-only user": self.reader_id}
        for who, user_id in people.items():
            with self.subTest(who=who, phases="none"):
                html = self.timeline_page(user_id)
                self.assertIn("No phases yet.", html)
                self.assertNotIn(ADD_DEFAULTS, html)
                self.assertNotIn(ADD_PHASE, html)

        self.add_build_phase()
        for who, user_id in people.items():
            with self.subTest(who=who, phases="one"):
                html = self.timeline_page(user_id)
                self.assertIn("1. Build", html)  # the phase is shown, but cannot be changed
                self.assertNotIn(ADD_PHASE, html)
                self.assertNotIn(SAVE_BUILD, html)


if __name__ == "__main__":
    unittest.main()
