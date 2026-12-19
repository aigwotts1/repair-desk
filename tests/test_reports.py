from base64 import b64decode
from contextlib import closing
from http.cookiejar import CookieJar
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, Request, build_opener

from app import create_server


class ReportingWorkflow(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "reports.sqlite3"
        server = create_server(self.database, 0)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        self.base = f"http://127.0.0.1:{server.server_port}"
        self.browser = build_opener(HTTPCookieProcessor(CookieJar()))

    def request(self, path="/", data=None):
        body = urlencode(data).encode("utf-8") if data is not None else None
        with self.browser.open(self.base + path, body, timeout=5) as response:
            return response.read().decode("utf-8")

    def csrf(self):
        return re.search(r'name="csrf" value="([^"]+)"', self.request("/home")).group(1)

    def select_account(self, account):
        return self.request("/session", {"account": account, "csrf": self.csrf()})

    def test_home_lists_roles_and_keeps_current_dashboard_available(self):
        home = self.request()
        for role in ("Resident", "Building manager", "Technician"):
            self.assertIn(f"<h2>{role}</h2>", home)
        dashboard = self.select_account("manager")
        self.assertIn('<a href="/home">Home</a>', dashboard)
        self.assertIn("Ana Lewis · Building manager", dashboard)
        self.assertIn('href="#reports"', dashboard)
        self.assertIn('href="#incidents"', dashboard)
        self.assertIn('<a href="/">My dashboard</a>', self.request("/home"))
        self.assertIn("Manager dashboard", self.request())

    def test_resident_report_visible_to_author_and_manager_only(self):
        self.select_account("maya")
        page = self.request("/reports", {
            "csrf": self.csrf(),
            "location": "East stairwell",
            "description": "Leak near <landing>",
            "resident": "dev",
        })
        self.assertIn("Leak near &lt;landing&gt;", page)
        self.assertNotIn("Leak near <landing>", page)

        page = self.select_account("dev")
        self.assertNotIn("East stairwell", page)
        self.assertIn("No reports yet.", page)

        page = self.select_account("manager")
        self.assertIn("East stairwell", page)
        self.assertIn("· Maya Rao ·", page)

    def test_rejects_wrong_role_and_missing_token(self):
        self.select_account("manager")
        with self.assertRaises(HTTPError) as wrong_role:
            self.request("/reports", {"csrf": self.csrf(), "location": "Hall", "description": "Leak"})
        self.assertEqual(wrong_role.exception.code, 403)

        self.select_account("maya")
        with self.assertRaises(HTTPError) as no_token:
            self.request("/reports", {"location": "Hall", "description": "Leak"})
        self.assertEqual(no_token.exception.code, 403)
        self.assertIn("No reports yet.", self.request())

    def test_linking_reports_preserves_each_residents_private_details(self):
        for account, description in (("maya", "Water above my door"), ("dev", "Dripping near my window")):
            self.select_account(account)
            self.request("/reports", {
                "csrf": self.csrf(), "location": "Stairwell", "description": description,
            })

        self.select_account("manager")
        page = self.link_report(1, "new")
        self.assertIn('<option value="1">Incident #1', page)
        page = self.link_report(2, 1)
        self.assertEqual(page.count("Incident #1 · Open"), 2)
        self.assertIn("Report #1 · Maya Rao", page)
        self.assertIn("Report #2 · Dev Shah", page)
        self.assertEqual(self.link_report(2, 1).count("Incident #1 · Open"), 2)

        with self.assertRaises(HTTPError) as already_linked:
            self.link_report(2, "new")
        self.assertEqual(already_linked.exception.code, 409)

        page = self.select_account("maya")
        self.assertIn("Incident #1 · Open", page)
        self.assertIn("Water above my door", page)
        self.assertNotIn("Dripping near my window", page)
        self.assertNotIn("Report #2", page)

        page = self.select_account("dev")
        self.assertIn("Incident #1 · Open", page)
        self.assertIn("Dripping near my window", page)
        self.assertNotIn("Water above my door", page)
        self.assertNotIn("Report #1", page)

    def test_link_requires_manager_and_existing_records(self):
        self.select_account("maya")
        self.request("/reports", {"csrf": self.csrf(), "location": "Hall", "description": "Leak"})
        with self.assertRaises(HTTPError) as wrong_role:
            self.link_report(1, "new")
        self.assertEqual(wrong_role.exception.code, 403)
        self.assertIn("Awaiting triage", self.request())

        self.select_account("manager")
        for report_id, incident_id in ((999, "new"), (1, 999)):
            with self.assertRaises(HTTPError) as missing:
                self.link_report(report_id, incident_id)
            self.assertEqual(missing.exception.code, 404)
        self.assertIn("Incident #1 · Open", self.link_report(1, "new"))

    def link_report(self, report_id, incident_id):
        return self.request("/incidents/link", {
            "csrf": self.csrf(), "report_id": report_id, "incident_id": incident_id,
        })

    def test_shared_repair_lifecycle_and_reopening_preserve_history(self):
        for account in ("maya", "dev"):
            self.select_account(account)
            self.request("/reports", {
                "csrf": self.csrf(), "location": "East stairwell", "description": "Private report",
            })
        self.select_account("manager")
        self.link_report(1, "new")
        self.link_report(2, 1)

        def update(action, **fields):
            return self.request("/incidents/update", {
                "csrf": self.csrf(), "incident_id": fields.pop("incident_id", 1), "action": action, **fields,
            })

        self.assertIn("Incident #1 · Assigned", update("assign", technician="sam"))
        self.assertNotIn("East stairwell", self.select_account("noor"))
        with self.assertRaises(HTTPError) as unassigned:
            update("accept")
        self.assertEqual(unassigned.exception.code, 404)

        self.assertNotIn("Private report", self.select_account("sam"))
        with self.assertRaises(HTTPError) as too_early:
            update("complete", notes="Replaced valve")
        self.assertEqual(too_early.exception.code, 409)
        self.assertIn("In progress", update("accept"))
        with self.assertRaises(HTTPError) as blank_notes:
            update("complete", notes=" ")
        self.assertEqual(blank_notes.exception.code, 422)
        self.assertIn("Replaced valve", update("complete", notes="Replaced valve"))
        with self.assertRaises(HTTPError) as already_repaired:
            update("complete", notes="Second completion")
        self.assertEqual(already_repaired.exception.code, 409)

        for account in ("maya", "dev"):
            page = self.select_account(account)
            self.assertIn("Incident #1 · Repaired", page)
            self.assertNotIn("Replaced valve", page)
        with self.assertRaises(HTTPError) as resident:
            update("assign", technician="noor")
        self.assertEqual(resident.exception.code, 403)
        self.assertIn("Replaced valve", self.select_account("manager"))

        self.select_account("dev")
        self.request("/reports", {
            "csrf": self.csrf(), "location": "West hallway", "description": "Other issue",
        })
        self.select_account("manager")
        self.link_report(3, "new")
        self.select_account("maya")
        with self.assertRaises(HTTPError) as unrelated:
            update("reopen", incident_id=2, repair_id=1)
        self.assertEqual(unrelated.exception.code, 404)

        self.assertIn('name="repair_id" value="1"', self.request())
        self.assertIn("Incident #1 · Reopened", update("reopen", repair_id=1))
        self.assertIn("Incident #1 · Reopened", self.select_account("dev"))
        with self.assertRaises(HTTPError) as duplicate:
            update("reopen", repair_id=1)
        self.assertEqual(duplicate.exception.code, 409)

        self.assertIn("Replaced valve", self.select_account("sam"))
        update("accept")
        update("complete", notes="Sealed a second leak")
        timeline = self.select_account("manager")
        self.assertLess(timeline.index("Replaced valve"), timeline.index("<strong>Reopened</strong>"))
        self.assertLess(timeline.index("<strong>Reopened</strong>"), timeline.index("Sealed a second leak"))
        self.assertEqual(timeline.count("<strong>Reopened</strong>"), 1)

        self.select_account("maya")
        with self.assertRaises(HTTPError) as stale:
            update("reopen", repair_id=1)
        self.assertEqual(stale.exception.code, 409)
        self.assertIn("Incident #1 · Repaired", self.request())


    def test_deadline_flags_active_repairs_and_resets_on_reopening(self):
        self.select_account("maya")
        self.request("/reports", {"csrf": self.csrf(), "location": "Hall", "description": "Leak"})
        self.select_account("manager")
        self.link_report(1, "new")

        def update(action, **fields):
            return self.request("/incidents/update", {
                "csrf": self.csrf(), "incident_id": 1, "action": action, **fields,
            })

        assigned = update("assign", technician="sam")
        self.assertIn("Due ", assigned)
        self.assertNotIn("Overdue", assigned)
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("UPDATE incident_deadlines SET due_at = '2000-01-01 00:00:00'")
        self.assertIn("Overdue", self.request())
        self.assertIn("Overdue", self.select_account("sam"))
        self.assertIn("Overdue", update("accept"))
        self.assertNotIn("Overdue", update("complete", notes="Fixed leak"))

        self.assertNotIn("Due ", self.select_account("maya"))
        update("reopen", repair_id=1)
        reopened = self.select_account("manager")
        self.assertIn("Reopened", reopened)
        self.assertIn("Due ", reopened)
        self.assertNotIn("Overdue", reopened)
        self.assertNotIn("2000-01-01", reopened)

    def test_photo_uploads_follow_report_and_repair_permissions(self):
        png = b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
            "/x8AAwMCAO+a/1sAAAAASUVORK5CYII="
        )

        def upload(path, photo, **fields):
            boundary = "repair-desk-test-boundary"
            fields["csrf"] = self.csrf()
            parts = [
                f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode()
                for key, value in fields.items()
            ]
            parts.extend([
                f'--{boundary}\r\nContent-Disposition: form-data; name="photo"; filename="demo.png"\r\n'
                'Content-Type: image/png\r\n\r\n'.encode(),
                photo, f'\r\n--{boundary}--\r\n'.encode(),
            ])
            request = Request(self.base + path, b"".join(parts), {
                "Content-Type": f"multipart/form-data; boundary={boundary}",
            })
            with self.browser.open(request, timeout=5) as response:
                return response.read().decode("utf-8")

        def assert_photo(path):
            with self.browser.open(self.base + path, timeout=5) as response:
                self.assertEqual(response.headers.get_content_type(), "image/png")
                self.assertEqual(response.headers["Cache-Control"], "private, no-store")
                self.assertEqual(response.read(), png)

        def assert_hidden(path):
            with self.assertRaises(HTTPError) as denied:
                self.request(path)
            self.assertEqual(denied.exception.code, 404)

        report_photo = "/photos/reports/1"
        repair_photo = "/photos/repairs/1"
        self.select_account("maya")
        for invalid_photo in (b"<svg/>", png + b"x" * (2 * 1024 * 1024)):
            with self.assertRaises(HTTPError) as invalid:
                upload("/reports", invalid_photo, location="Hall", description="Leak")
            self.assertEqual(invalid.exception.code, 400)
        self.assertIn("No reports yet", self.request())
        self.assertIn(report_photo, upload("/reports", png, location="Hall", description="Leak"))
        assert_photo(report_photo)

        self.select_account("manager")
        assert_photo(report_photo)
        self.link_report(1, "new")
        self.request("/incidents/update", {
            "csrf": self.csrf(), "action": "assign", "incident_id": "1", "technician": "sam",
        })
        self.select_account("sam")
        assert_hidden(report_photo)
        self.request("/incidents/update", {
            "csrf": self.csrf(), "action": "accept", "incident_id": "1",
        })
        self.assertIn(repair_photo, upload(
            "/incidents/update", png, action="complete", incident_id="1", notes="Fixed leak",
        ))
        assert_photo(repair_photo)
        self.select_account("noor")
        assert_hidden(repair_photo)
        self.select_account("dev")
        assert_hidden(report_photo)
        self.select_account("maya")
        assert_hidden(repair_photo)
        self.request("/incidents/update", {
            "csrf": self.csrf(), "action": "reopen", "incident_id": "1", "repair_id": "1",
        })
        self.assertIn(repair_photo, self.select_account("manager"))
        assert_photo(repair_photo)

    def test_rejects_blank_report(self):
        self.select_account("maya")
        with self.assertRaises(HTTPError) as invalid:
            self.request("/reports", {"csrf": self.csrf(), "location": " ", "description": "Leak"})
        self.assertEqual(invalid.exception.code, 422)
        self.assertIn("No reports yet.", self.request())


if __name__ == "__main__":
    unittest.main()
