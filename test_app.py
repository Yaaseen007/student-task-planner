import os
import re
import sqlite3
import tempfile
import unittest

import app as planner_app


class StudentTaskPlannerTests(unittest.TestCase):
    """Basic functional tests for the Student Task Planner Flask app."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_tasks.db")
        self.original_db = planner_app.app.config["DATABASE"]
        planner_app.app.config["DATABASE"] = self.db_path
        planner_app.app.config["TESTING"] = True
        self.client = planner_app.app.test_client()

    def tearDown(self) -> None:
        planner_app.app.config["DATABASE"] = self.original_db
        planner_app.app.config["TESTING"] = False
        self.temp_dir.cleanup()

    def _get_tasks_from_db(self) -> list[sqlite3.Row]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            return conn.execute(
                "SELECT id, title, due_date, completed FROM tasks ORDER BY id ASC"
            ).fetchall()
        finally:
            conn.close()

    def _extract_summary_counts(self, html: str) -> tuple[str, str, str]:
        total = re.search(
            r'stat-total">.*?<strong class="stat-value">(\d+)</strong>',
            html,
            re.DOTALL,
        )
        pending = re.search(
            r'stat-pending">.*?<strong class="stat-value">(\d+)</strong>',
            html,
            re.DOTALL,
        )
        completed = re.search(
            r'stat-completed">.*?<strong class="stat-value">(\d+)</strong>',
            html,
            re.DOTALL,
        )
        self.assertIsNotNone(total)
        self.assertIsNotNone(pending)
        self.assertIsNotNone(completed)
        return total.group(1), pending.group(1), completed.group(1)

    def test_homepage_title_and_empty_summary(self) -> None:
        response = self.client.get("/")
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn("<title>Student Task Planner</title>", html)
        self.assertIn("<h1>Student Task Planner</h1>", html)
        self.assertIn("No study tasks yet", html)
        self.assertEqual(self._extract_summary_counts(html), ("0", "0", "0"))

        css_response = self.client.get("/static/style.css")
        self.assertEqual(css_response.status_code, 200)
        css_response.close()

    def test_add_task_and_summary_counts(self) -> None:
        response = self.client.post(
            "/add",
            data={"title": "Revise Operating Systems", "due_date": "2026-12-20"},
            follow_redirects=True,
        )
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn("Revise Operating Systems", html)
        self.assertIn("Dec 20, 2026", html)
        self.assertEqual(self._extract_summary_counts(html), ("1", "1", "0"))

        tasks = self._get_tasks_from_db()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["title"], "Revise Operating Systems")
        self.assertEqual(tasks[0]["due_date"], "2026-12-20")
        self.assertEqual(tasks[0]["completed"], 0)

    def test_add_task_validation_rejects_blank_or_invalid_date(self) -> None:
        resp_empty = self.client.post(
            "/add",
            data={"title": "   ", "due_date": "2026-12-20"},
            follow_redirects=True,
        )
        self.assertEqual(resp_empty.status_code, 200)
        self.assertIn("Please enter a study task name.", resp_empty.get_data(as_text=True))

        resp_bad_date = self.client.post(
            "/add",
            data={"title": "Read Chapter 2", "due_date": "not-a-date"},
            follow_redirects=True,
        )
        self.assertEqual(resp_bad_date.status_code, 200)
        self.assertIn("Please choose a valid due date.", resp_bad_date.get_data(as_text=True))
        self.assertEqual(len(self._get_tasks_from_db()), 0)

    def test_complete_and_undo_task(self) -> None:
        self.client.post(
            "/add",
            data={"title": "Complete Math Problem Set", "due_date": "2026-12-18"},
        )
        task_id = self._get_tasks_from_db()[0]["id"]

        # Mark as completed
        complete_resp = self.client.post(
            f"/complete/{task_id}", follow_redirects=True
        )
        complete_html = complete_resp.get_data(as_text=True)
        self.assertEqual(complete_resp.status_code, 200)
        self.assertEqual(self._get_tasks_from_db()[0]["completed"], 1)
        self.assertIn("Task marked as completed!", complete_html)
        self.assertEqual(self._extract_summary_counts(complete_html), ("1", "0", "1"))

        # Undo back to pending
        undo_resp = self.client.post(f"/complete/{task_id}", follow_redirects=True)
        undo_html = undo_resp.get_data(as_text=True)
        self.assertEqual(undo_resp.status_code, 200)
        self.assertEqual(self._get_tasks_from_db()[0]["completed"], 0)
        self.assertEqual(self._extract_summary_counts(undo_html), ("1", "1", "0"))

    def test_delete_task(self) -> None:
        self.client.post(
            "/add",
            data={"title": "Prepare Lab Notes", "due_date": "2026-12-19"},
        )
        task_id = self._get_tasks_from_db()[0]["id"]

        delete_resp = self.client.post(f"/delete/{task_id}", follow_redirects=True)
        html = delete_resp.get_data(as_text=True)

        self.assertEqual(delete_resp.status_code, 200)
        self.assertIn("Task deleted.", html)
        self.assertNotIn("Prepare Lab Notes", html)
        self.assertEqual(self._extract_summary_counts(html), ("0", "0", "0"))
        self.assertEqual(len(self._get_tasks_from_db()), 0)

    def test_sqlite_persistence_across_new_client(self) -> None:
        self.client.post(
            "/add",
            data={"title": "Persistent Study Task", "due_date": "2026-12-25"},
        )
        task_id = self._get_tasks_from_db()[0]["id"]
        self.client.post(f"/complete/{task_id}")

        # Simulate a fresh client/restart pointing to the same SQLite database file
        new_client = planner_app.app.test_client()
        response = new_client.get("/")
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn("Persistent Study Task", html)
        self.assertIn("Completed", html)

    def test_health_endpoint(self) -> None:
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "healthy"})

    def test_health_endpoint_unhealthy_when_db_error(self) -> None:
        # Point DATABASE to the directory itself so sqlite3.connect fails
        planner_app.app.config["DATABASE"] = self.temp_dir.name
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.get_json(), {"status": "unhealthy"})


if __name__ == "__main__":
    unittest.main()
