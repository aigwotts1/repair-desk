"""Local Repair Desk prototype with synthetic demo accounts."""
import argparse
from contextlib import closing, nullcontext
from dataclasses import dataclass
from email import policy
from email.parser import BytesParser
from html import escape
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import secrets
import sqlite3
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs


@dataclass(frozen=True)
class Account:
    name: str
    role: str


ACCOUNTS = {
    "maya": Account("Maya Rao", "resident"),
    "dev": Account("Dev Shah", "resident"),
    "manager": Account("Ana Lewis", "manager"),
    "sam": Account("Sam Patel", "technician"),
    "noor": Account("Noor Ali", "technician"),
}

PHOTO_LIMIT = 2 * 1024 * 1024
PHOTO_INPUT = """<label>Photo (optional, JPEG or PNG, up to 2 MiB)
    <input type="file" name="photo" accept="image/jpeg,image/png"></label>"""


def parse_upload(content_type, body):
    header = f"Content-Type: {content_type}\r\n\r\n".encode("ascii")
    message = BytesParser(policy=policy.default).parsebytes(header + body)
    if not message.is_multipart() or message.defects:
        raise ValueError("Invalid upload form")
    fields = {}
    photo = None
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        data = part.get_payload(decode=True)
        if part.get_content_disposition() != "form-data" or not name or data is None or name in fields:
            raise ValueError("Invalid upload field")
        if part.get_filename() is None and name != "photo":
            fields[name] = [data.decode("utf-8")]
            continue
        if name != "photo":
            raise ValueError("Unexpected file field")
        fields[name] = []
        if not data:
            continue
        if len(data) > PHOTO_LIMIT:
            raise ValueError("Choose a photo up to 2 MiB")
        if data.startswith(b"\x89PNG\r\n\x1a\n") and data.endswith(b"IEND\xaeB\x60\x82"):
            media_type = "image/png"
        elif data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9"):
            media_type = "image/jpeg"
        else:
            raise ValueError("Choose a JPEG or PNG photo")
        photo = (media_type, data)
    return fields, photo


ROLE_DETAILS = {
    "resident": ("Resident", "Report a problem and follow your repairs."),
    "manager": ("Building manager", "Review reports, link related issues, and assign repairs."),
    "technician": ("Technician", "Accept assigned work and record the repair."),
}

PAGE_STYLE = """
* { box-sizing: border-box; }
body { margin: 0; min-height: 100vh; display: flex; flex-direction: column; background: #f4f6fa; color: #172339; font: 16px/1.55 system-ui, sans-serif; }
a { color: #234fc0; }
header { background: #142340; color: white; }
.bar, .footer-bar { width: min(100% - 36px, 1080px); margin: auto; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; padding: 16px 0; }
.brand { font-size: 1.2rem; font-weight: 750; }
header a { color: white; text-decoration: none; }
header nav, .page-nav { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
header nav a { padding: 6px 12px; border: 1px solid #7182a4; border-radius: 8px; }
.identity { color: #dce7ff; font-size: .9rem; }
main { width: min(100% - 36px, 1080px); margin: 30px auto 50px; flex: 1; }
.hero { padding: clamp(20px, 4vw, 36px); background: #e9efff; border-radius: 16px; margin-bottom: 24px; }
h1 { font-size: clamp(1.9rem, 5vw, 3rem); line-height: 1.15; margin: 6px 0 10px; letter-spacing: -.035em; }
h2, h3 { line-height: 1.25; margin: 0 0 12px; }
.hero p { margin: 0; }
.role-label { color: #274886; font-weight: 750; }
.role-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 250px), 1fr)); gap: 16px; align-items: stretch; }
section, article { background: white; border: 1px solid #dbe2ee; border-radius: 14px; padding: 20px; margin: 12px 0; }
.role-grid section { margin: 0; }
.role-grid form + form { margin-top: 9px; }
.role-grid button { width: 100%; text-align: left; }
.page-nav { margin: 0 0 24px; }
.page-nav a, .secondary { display: inline-block; padding: 7px 12px; border: 1px solid #aebce1; border-radius: 8px; background: white; text-decoration: none; font-weight: 650; }
.region { margin: 28px 0; }
label { display: block; font-weight: 600; margin: 12px 0; }
input:not([type=hidden]), textarea, select { display: block; max-width: 100%; width: 100%; margin-top: 4px; padding: 10px; border: 1px solid #8b9ab3; border-radius: 8px; color: inherit; background: white; font: inherit; }
button { background: #234fc0; color: white; border: 0; border-radius: 8px; padding: 9px 15px; cursor: pointer; font: inherit; font-weight: 650; }
button:hover { background: #173b96; }
:focus-visible { outline: 3px solid #5179ed; outline-offset: 3px; }
small, footer { color: #485a73; }
footer { background: white; border-top: 1px solid #dbe2ee; }
.description { white-space: pre-wrap; overflow-wrap: anywhere; }
.error { color: #a02121; }
"""


def connect(database):
    connection = sqlite3.connect(database)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.row_factory = sqlite3.Row
    return connection


def seed_demo(connection):
    """Create a reviewable set of cases in the empty demo database."""
    connection.executemany(
        "INSERT INTO reports (id, resident, location, description) VALUES (?, ?, ?, ?)",
        [
            (1, "maya", "East stairwell", "Water is dripping onto the second-floor landing."),
            (2, "dev", "East stairwell", "A puddle is spreading across the second-floor landing."),
            (3, "maya", "Laundry room", "The ceiling light stopped working."),
            (4, "dev", "Courtyard gate", "The gate latch sticks when closing."),
        ],
    )
    connection.executemany(
        "INSERT INTO incidents (id, status) VALUES (?, ?)",
        [(1, "In progress"), (2, "Repaired")],
    )
    connection.executemany(
        "INSERT INTO incident_reports (report_id, incident_id) VALUES (?, ?)",
        [(3, 1), (4, 2)],
    )
    connection.executemany(
        "INSERT INTO incident_assignments (incident_id, technician) VALUES (?, ?)",
        [(1, "noor"), (2, "sam")],
    )
    connection.execute("""
        INSERT INTO incident_deadlines (incident_id, due_at)
        VALUES (1, datetime('now', '-2 hours'))
    """)
    connection.execute("""
        INSERT INTO repairs (incident_id, technician, notes, created_at)
        VALUES (2, 'sam', 'Aligned the gate latch and checked that the gate closes.', datetime('now', '-1 day'))
    """)


def create_server(database, port, *, demo=False, host="127.0.0.1"):
    with closing(connect(database)) as connection, connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY,
                resident TEXT NOT NULL,
                location TEXT NOT NULL,
                description TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY,
                status TEXT NOT NULL DEFAULT 'Open'
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS incident_reports (
                report_id INTEGER PRIMARY KEY REFERENCES reports(id),
                incident_id INTEGER NOT NULL REFERENCES incidents(id)
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS incident_assignments (
                incident_id INTEGER PRIMARY KEY REFERENCES incidents(id),
                technician TEXT NOT NULL
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS repairs (
                id INTEGER PRIMARY KEY,
                incident_id INTEGER NOT NULL REFERENCES incidents(id),
                technician TEXT NOT NULL,
                notes TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS repair_reopenings (
                repair_id INTEGER PRIMARY KEY REFERENCES repairs(id),
                report_id INTEGER NOT NULL REFERENCES reports(id),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS report_photos (
                report_id INTEGER PRIMARY KEY REFERENCES reports(id),
                media_type TEXT NOT NULL,
                data BLOB NOT NULL
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS repair_photos (
                repair_id INTEGER PRIMARY KEY REFERENCES repairs(id),
                media_type TEXT NOT NULL,
                data BLOB NOT NULL
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS incident_deadlines (
                incident_id INTEGER PRIMARY KEY REFERENCES incidents(id),
                due_at TEXT NOT NULL
            )
        """)
        connection.execute("""
            INSERT OR IGNORE INTO incident_deadlines (incident_id, due_at)
            SELECT id, datetime('now', '+48 hours') FROM incidents
            WHERE status IN ('Assigned', 'In progress', 'Reopened')
        """)
        if demo:
            seed_demo(connection)
    server = HTTPServer((host, port), RepairDesk)
    server.database = database
    server.public_demo = host != "127.0.0.1"
    server.sessions = {}
    return server


class RepairDesk(BaseHTTPRequestHandler):
    def session(self):
        cookies = SimpleCookie(self.headers.get("Cookie", ""))
        cookie = cookies.get("repair_desk")
        token = cookie.value if cookie else ""
        return token, self.server.sessions.get(token)

    def send_page(self, content, status=200, cookie=None):
        _, session = self.session()
        account = ACCOUNTS.get(session[0]) if session else None
        identity = ""
        dashboard = ""
        if account:
            identity = f'<span class="identity">{account.name} · {ROLE_DETAILS[account.role][0]}</span>'
            dashboard = '<a href="/">My dashboard</a>'
        notice = '<p class="hero">Shared public demo. Use fictional reports and photos only. Changes may reset.</p>' if self.server.public_demo else ""
        page = f"""<!doctype html><html lang="en"><meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>Repair Desk</title><style>{PAGE_STYLE}</style>
        <body><header><div class="bar"><a class="brand" href="/home">Repair Desk</a>
        <nav aria-label="Main navigation"><a href="/home">Home</a>{dashboard}{identity}</nav></div></header>
        <main>{notice}{content}</main><footer><div class="footer-bar"><span>Repair Desk · Demo</span>
        <a href="/home">Choose a demo account</a></div></footer></body></html>"""
        data = page.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", f"repair_desk={cookie}; Path=/; HttpOnly; SameSite=Strict")
        self.end_headers()
        self.wfile.write(data)

    def redirect_home(self, cookie=None):
        self.send_response(303)
        self.send_header("Location", "/")
        if cookie:
            self.send_header("Set-Cookie", f"repair_desk={cookie}; Path=/; HttpOnly; SameSite=Strict")
        self.end_headers()

    def do_GET(self):
        if self.path.startswith(("/photos/reports/", "/photos/repairs/")):
            self.serve_photo()
            return
        if self.path not in ("/", "/home"):
            self.send_error(404)
            return
        self.dashboard(show_home=self.path == "/home")

    def serve_photo(self):
        _, _, kind, photo_id = self.path.split("/", 3)
        _, session = self.session()
        account_id = session[0] if session else ""
        account = ACCOUNTS.get(account_id)
        if account is None or not photo_id.isascii() or not photo_id.isdecimal() or len(photo_id) > 18:
            self.send_error(404)
            return
        is_manager = account.role == "manager"
        with closing(connect(self.server.database)) as connection:
            if kind == "reports":
                photo = connection.execute("""
                    SELECT report_photos.media_type, report_photos.data
                    FROM report_photos JOIN reports ON reports.id = report_photos.report_id
                    WHERE reports.id = ? AND (reports.resident = ? OR ?)
                """, (photo_id, account_id, is_manager)).fetchone()
            else:
                photo = connection.execute("""
                    SELECT repair_photos.media_type, repair_photos.data
                    FROM repair_photos JOIN repairs ON repairs.id = repair_photos.repair_id
                    LEFT JOIN incident_assignments ON incident_assignments.incident_id = repairs.incident_id
                    WHERE repairs.id = ? AND (incident_assignments.technician = ? OR ?)
                """, (photo_id, account_id, is_manager)).fetchone()
        if photo is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", photo["media_type"])
        self.send_header("Content-Length", str(len(photo["data"])))
        self.send_header("Cache-Control", "private, no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(photo["data"])

    def dashboard(self, error="", location="", description="", status=200, show_home=False):
        token, session = self.session()
        cookie = None
        if session is None:
            token = cookie = secrets.token_urlsafe(32)
            session = ("", secrets.token_urlsafe(32))
            self.server.sessions[token] = session
        account_id, csrf = session
        account = ACCOUNTS.get(account_id)
        if account is None or show_home:
            role_cards = []
            for role, (title, description) in ROLE_DETAILS.items():
                choices = "".join(
                    f"""<form method="post" action="/session">
                    <input type="hidden" name="csrf" value="{csrf}">
                    <button name="account" value="{key}">Continue as {person.name}</button></form>"""
                    for key, person in ACCOUNTS.items() if person.role == role
                )
                role_cards.append(f"<section><h2>{title}</h2><p>{description}</p>{choices}</section>")
            self.send_page("""<div class="hero"><h1>Building maintenance</h1>
                <p>Choose a demo account.</p></div><div class="role-grid">"""
                + "".join(role_cards) + "</div>", cookie=cookie)
            return

        role_title, role_description = ROLE_DETAILS[account.role]
        hero = f'<div class="hero"><span class="role-label">{role_title}</span>{{heading}}<p>{role_description}</p></div>'
        if account.role == "technician":
            self.send_page(hero.format(heading="<h1>Assigned repairs</h1>") + self.work_orders(csrf, account_id))
            return

        is_resident = account.role == "resident"
        form = ""
        message = f'<p class="error" role="alert">{escape(error)}</p>' if error else ""
        if is_resident:
            form = f"""<section id="new-report"><h2>Report a problem</h2>
              <form method="post" action="/reports" enctype="multipart/form-data">
                <input type="hidden" name="csrf" value="{csrf}">
                <label>Location<input name="location" maxlength="120" required value="{escape(location)}"></label>
                <label>Description<textarea name="description" rows="3" maxlength="2000" required>{escape(description)}</textarea></label>
                {PHOTO_INPUT}<button type="submit">Submit report</button>
              </form></section>"""

        query = """
            SELECT reports.*, incidents.id AS incident_id, incidents.status AS incident_status,
                (SELECT MAX(id) FROM repairs WHERE incident_id = incidents.id) AS latest_repair_id,
                EXISTS(SELECT 1 FROM report_photos WHERE report_id = reports.id) AS has_photo
            FROM reports
            LEFT JOIN incident_reports ON reports.id = incident_reports.report_id
            LEFT JOIN incidents ON incident_reports.incident_id = incidents.id
        """
        with closing(connect(self.server.database)) as connection:
            if is_resident:
                reports = connection.execute(
                    query + " WHERE resident = ? ORDER BY reports.id DESC", (account_id,)
                ).fetchall()
                options = ""
            else:
                reports = connection.execute(query + " ORDER BY reports.id DESC").fetchall()
                incidents = connection.execute("""
                    SELECT incidents.id, incidents.status, MIN(incident_reports.report_id) AS first_report
                    FROM incidents
                    JOIN incident_reports ON incidents.id = incident_reports.incident_id
                    GROUP BY incidents.id
                    ORDER BY incidents.id DESC
                """).fetchall()
                options = "".join(
                    f'<option value="{item["id"]}">Incident #{item["id"]} · '
                    f'Report #{item["first_report"]} · {escape(item["status"])}</option>'
                    for item in incidents
                )
        cards = []
        for report in reports:
            reporter = "" if is_resident else f" · {escape(ACCOUNTS[report['resident']].name)}"
            repair = "<p>Awaiting triage</p>"
            if report["incident_id"] is not None:
                repair = f"<p>Incident #{report['incident_id']} · {escape(report['incident_status'])}</p>"
                if is_resident and report["incident_status"] == "Repaired":
                    repair += f"""<form method="post" action="/incidents/update">
                      <input type="hidden" name="csrf" value="{csrf}">
                      <input type="hidden" name="incident_id" value="{report['incident_id']}">
                      <input type="hidden" name="repair_id" value="{report['latest_repair_id']}">
                      <button name="action" value="reopen">Reopen incident</button>
                    </form>"""
            elif not is_resident:
                repair = f"""<form method="post" action="/incidents/link">
                  <input type="hidden" name="csrf" value="{csrf}">
                  <input type="hidden" name="report_id" value="{report['id']}">
                  <label>Incident for report #{report['id']}
                    <select name="incident_id">
                      <option value="new">Create a new incident</option>{options}
                    </select>
                  </label>
                  <button type="submit">Link report</button>
                </form>"""
            photo_link = (
                f'<p><a href="/photos/reports/{report["id"]}">View report photo</a></p>'
                if report["has_photo"] else ""
            )
            cards.append(f"""<article><h3>{escape(report['location'])}</h3>
              <small>Report #{report['id']}{reporter} · {report['created_at']} UTC</small>
              <p class="description">{escape(report['description'])}</p>{photo_link}{repair}</article>""")
        if is_resident:
            heading = "Resident dashboard"
            navigation = '<a href="#new-report">Report a problem</a><a href="#reports">My reports</a>'
            reports_title = "My reports"
            jobs = ""
        else:
            heading = "Manager dashboard"
            navigation = '<a href="#reports">Building reports</a><a href="#incidents">Repair incidents</a>'
            reports_title = "Building reports"
            jobs = f'<div class="region" id="incidents">{self.work_orders(csrf)}</div>'
        results = "".join(cards) or "<p>No reports yet.</p>"
        self.send_page(
            hero.format(heading=f"<h1>{heading}</h1>") +
            f'<nav class="page-nav" aria-label="Dashboard sections">{navigation}</nav>'
            f'{message}{form}<div class="region" id="reports"><h2>{reports_title}</h2>{results}</div>{jobs}',
            status,
        )

    def work_orders(self, csrf, technician=None):
        query = """
            SELECT incidents.id, incidents.status, incident_assignments.technician, reports.location,
                incident_deadlines.due_at,
                incident_deadlines.due_at <= CURRENT_TIMESTAMP AS overdue
            FROM incidents
            LEFT JOIN incident_assignments ON incident_assignments.incident_id = incidents.id
            LEFT JOIN incident_deadlines ON incident_deadlines.incident_id = incidents.id
            JOIN reports ON reports.id = (
                SELECT MIN(report_id) FROM incident_reports WHERE incident_id = incidents.id
            )
        """
        with closing(connect(self.server.database)) as connection:
            if technician is None:
                jobs = connection.execute(query + " ORDER BY incidents.id DESC").fetchall()
            else:
                jobs = connection.execute(
                    query + " WHERE incident_assignments.technician = ? ORDER BY incidents.id DESC",
                    (technician,),
                ).fetchall()

            histories = {
                job["id"]: connection.execute("""
                    SELECT repairs.id, repairs.notes, repairs.created_at, repair_reopenings.created_at AS reopened_at,
                        EXISTS(SELECT 1 FROM repair_photos WHERE repair_id = repairs.id) AS has_photo
                    FROM repairs LEFT JOIN repair_reopenings ON repairs.id = repair_reopenings.repair_id
                    WHERE repairs.incident_id = ? ORDER BY repairs.id
                """, (job["id"],)).fetchall()
                for job in jobs
            }

        options = "".join(
            f'<option value="{key}">{worker.name}</option>'
            for key, worker in ACCOUNTS.items() if worker.role == "technician"
        )
        cards = []
        for job in jobs:
            job_id = job["id"]
            status = job["status"]
            assigned = ACCOUNTS.get(job["technician"])
            content = ""
            if technician is None and status == "Open":
                content = f"""<label>Technician for incident #{job_id}
                    <select name="technician">{options}</select></label>
                    <button name="action" value="assign">Assign technician</button>"""
            elif technician is not None and status in ("Assigned", "Reopened"):
                content = '<button name="action" value="accept">Accept repair</button>'
            elif technician is not None and status == "In progress":
                content = f"""<label>Repair notes
                    <textarea name="notes" rows="3" maxlength="2000" required></textarea></label>
                    {PHOTO_INPUT}<button name="action" value="complete">Mark repaired</button>"""
            if content:
                content = f"""<form method="post" action="/incidents/update" enctype="multipart/form-data">
                    <input type="hidden" name="csrf" value="{csrf}">
                    <input type="hidden" name="incident_id" value="{job_id}">{content}</form>"""
            timeline = []
            for repair in histories[job_id]:
                photo_link = (
                    f'<p><a href="/photos/repairs/{repair["id"]}">View repair photo</a></p>'
                    if repair["has_photo"] else ""
                )
                timeline.append(
                    f'<li><strong>Repaired</strong> · {repair["created_at"]} UTC'
                    f'<p class="description">{escape(repair["notes"])}</p>{photo_link}</li>'
                )
                if repair["reopened_at"]:
                    timeline.append(f'<li><strong>Reopened</strong> · {repair["reopened_at"]} UTC</li>')
            history = "<h4>Repair history</h4><ol>" + "".join(timeline) + "</ol>" if timeline else ""
            deadline = ""
            if job["due_at"] and status != "Repaired":
                label = '<strong class="error">Overdue</strong> · ' if job["overdue"] else ""
                deadline = f'<p>{label}Due {job["due_at"]} UTC</p>'
            name = f" · {assigned.name}" if assigned else ""
            cards.append(f"""<article><h3>Incident #{job_id}</h3>
                <p>{escape(job["location"])} · {escape(status)}{name}</p>{deadline}{history}{content}</article>""")
        if technician is None:
            return "<h2>Repair incidents</h2>" + ("".join(cards) or "<p>No incidents yet.</p>")
        return "".join(cards) or "<p>No assigned repairs yet.</p>"

    def do_POST(self):
        if self.path not in ("/session", "/reports", "/incidents/link", "/incidents/update"):
            self.send_error(404)
            return
        content_type = self.headers.get_content_type()
        multipart = content_type == "multipart/form-data" and self.path in ("/reports", "/incidents/update")
        if not multipart and content_type != "application/x-www-form-urlencoded":
            self.send_error(415)
            return
        size = self.headers.get("Content-Length", "")
        limit = PHOTO_LIMIT + 32768 if multipart else 32768
        if not size.isascii() or not size.isdecimal() or len(size) > 7 or int(size) > limit:
            self.send_error(413, "Invalid request length or photo too large")
            return
        photo = None
        try:
            body = self.rfile.read(int(size))
            if multipart:
                fields, photo = parse_upload(self.headers["Content-Type"], body)
            else:
                fields = parse_qs(body.decode("utf-8"), max_num_fields=10)
        except (UnicodeError, ValueError):
            self.send_error(400, "Invalid form or photo. Use a JPEG or PNG up to 2 MiB.")
            return
        token, session = self.session()
        if session is None or not secrets.compare_digest(
            fields.get("csrf", [""])[0].encode("utf-8"), session[1].encode("utf-8")
        ):
            self.send_error(403)
            return
        if self.path == "/session":
            selected = fields.get("account", [""])[0]
            if selected not in ACCOUNTS:
                self.send_error(400, "Unknown demo account")
                return
            del self.server.sessions[token]
            new_token = secrets.token_urlsafe(32)
            self.server.sessions[new_token] = (selected, secrets.token_urlsafe(32))
            self.redirect_home(new_token)
            return
        account_id = session[0]
        account = ACCOUNTS.get(account_id)
        if self.path == "/incidents/link":
            if account is None or account.role != "manager":
                self.send_error(403)
                return
            self.link_report(fields)
            return
        if self.path == "/incidents/update":
            self.update_incident(account_id, account, fields, photo)
            return
        if account is None or account.role != "resident":
            self.send_error(403)
            return
        location = fields.get("location", [""])[0].strip()
        description = fields.get("description", [""])[0].strip()
        if not (0 < len(location) <= 120 and 0 < len(description) <= 2000):
            self.dashboard("Enter a location (up to 120 characters) and a description (up to 2,000).",
                           location, description, 422)
            return
        with closing(connect(self.server.database)) as connection, connection:
            report = connection.execute(
                "INSERT INTO reports (resident, location, description) VALUES (?, ?, ?)",
                (account_id, location, description),
            )
            if photo:
                connection.execute(
                    "INSERT INTO report_photos (report_id, media_type, data) VALUES (?, ?, ?)",
                    (report.lastrowid, *photo),
                )
        self.redirect_home()


    def link_report(self, fields):
        report_id = fields.get("report_id", [""])[0]
        incident_id = fields.get("incident_id", [""])[0]
        ids = [report_id] if incident_id == "new" else [report_id, incident_id]
        if any(not value.isascii() or not value.isdecimal() or len(value) > 18 for value in ids):
            self.send_error(400, "Invalid report or incident number")
            return

        with closing(connect(self.server.database)) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            report = connection.execute("""
                SELECT reports.id, incident_reports.incident_id
                FROM reports LEFT JOIN incident_reports ON reports.id = incident_reports.report_id
                WHERE reports.id = ?
            """, (report_id,)).fetchone()
            if report is None:
                self.send_error(404, "Report not found")
                return
            if report["incident_id"] is not None:
                if incident_id != "new" and report["incident_id"] == int(incident_id):
                    self.redirect_home()
                else:
                    self.send_error(409, "Report is already linked to an incident")
                return
            if incident_id == "new":
                incident_id = connection.execute("INSERT INTO incidents DEFAULT VALUES").lastrowid
            elif connection.execute("SELECT 1 FROM incidents WHERE id = ?", (incident_id,)).fetchone() is None:
                self.send_error(404, "Incident not found")
                return
            connection.execute(
                "INSERT INTO incident_reports (report_id, incident_id) VALUES (?, ?)",
                (report_id, incident_id),
            )
        self.redirect_home()


    def update_incident(self, account_id, account, fields, photo):
        action = fields.get("action", [""])[0]
        transitions = {
            "assign": ("manager", ("Open",), "Assigned"),
            "accept": ("technician", ("Assigned", "Reopened"), "In progress"),
            "complete": ("technician", ("In progress",), "Repaired"),
            "reopen": ("resident", ("Repaired",), "Reopened"),
        }
        if action not in transitions:
            self.send_error(400, "Unknown incident action")
            return
        if photo and action != "complete":
            self.send_error(400, "A repair photo can only be added on completion")
            return
        role, allowed_statuses, new_status = transitions[action]
        if account is None or account.role != role:
            self.send_error(403)
            return
        incident_id = fields.get("incident_id", [""])[0]
        if not incident_id.isascii() or not incident_id.isdecimal() or len(incident_id) > 18:
            self.send_error(400, "Invalid incident number")
            return

        technician = fields.get("technician", [""])[0]
        notes = fields.get("notes", [""])[0].strip()
        if action == "assign" and (technician not in ACCOUNTS or ACCOUNTS[technician].role != "technician"):
            self.send_error(422, "Select a technician")
            return
        if action == "complete" and not 0 < len(notes) <= 2000:
            self.send_error(422, "Enter repair notes up to 2,000 characters")
            return

        with closing(connect(self.server.database)) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            job = connection.execute("""
                SELECT incidents.status, incident_assignments.technician
                FROM incidents LEFT JOIN incident_assignments ON incident_assignments.incident_id = incidents.id
                WHERE incidents.id = ?
            """, (incident_id,)).fetchone()
            if job is None or (role == "technician" and job["technician"] != account_id):
                self.send_error(404, "Incident not found")
                return
            if action == "reopen":
                owned_report = connection.execute("""
                    SELECT reports.id FROM reports JOIN incident_reports ON reports.id = incident_reports.report_id
                    WHERE reports.resident = ? AND incident_reports.incident_id = ?
                    ORDER BY reports.id LIMIT 1
                """, (account_id, incident_id)).fetchone()
                if owned_report is None:
                    self.send_error(404, "Incident not found")
                    return
            if job["status"] not in allowed_statuses:
                self.send_error(409, "Incident status changed. Return to the dashboard and try again.")
                return
            if action == "assign":
                connection.execute(
                    "INSERT INTO incident_assignments (incident_id, technician) VALUES (?, ?)",
                    (incident_id, technician),
                )
            if action == "complete":
                repair = connection.execute(
                    "INSERT INTO repairs (incident_id, technician, notes) VALUES (?, ?, ?)",
                    (incident_id, account_id, notes),
                )
                if photo:
                    connection.execute(
                        "INSERT INTO repair_photos (repair_id, media_type, data) VALUES (?, ?, ?)",
                        (repair.lastrowid, *photo),
                    )
            if action == "reopen":
                repair_id = connection.execute(
                    "SELECT MAX(id) FROM repairs WHERE incident_id = ?", (incident_id,)
                ).fetchone()[0]
                if repair_id is None or fields.get("repair_id", [""])[0] != str(repair_id):
                    self.send_error(409, "Repair history changed. Return to the dashboard and try again.")
                    return
                connection.execute(
                    "INSERT INTO repair_reopenings (repair_id, report_id) VALUES (?, ?)",
                    (repair_id, owned_report["id"]),
                )
            if action in ("assign", "reopen"):
                connection.execute("""
                    INSERT INTO incident_deadlines (incident_id, due_at)
                    VALUES (?, datetime('now', '+48 hours'))
                    ON CONFLICT(incident_id) DO UPDATE SET due_at = excluded.due_at
                """, (incident_id,))
            connection.execute("UPDATE incidents SET status = ? WHERE id = ?", (new_status, incident_id))
        self.redirect_home()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--host", default="127.0.0.1", choices=("127.0.0.1", "0.0.0.0"))
    storage = parser.add_mutually_exclusive_group()
    storage.add_argument("--database", type=Path, default=Path("repair-desk.sqlite3"))
    storage.add_argument("--demo", action="store_true", help="Start with fresh sample data in temporary storage")
    args = parser.parse_args()
    if args.host == "0.0.0.0" and not args.demo:
        parser.error("Public hosting requires --demo with synthetic temporary data.")
    directory = TemporaryDirectory(prefix="repair-desk-") if args.demo else nullcontext()
    with directory as temporary_path:
        database = Path(temporary_path) / "demo.sqlite3" if args.demo else args.database
        with create_server(database, args.port, demo=args.demo, host=args.host) as server:
            print(f"Repair Desk is running at http://127.0.0.1:{server.server_port}", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
