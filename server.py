#!/usr/bin/env python3
"""
Saminathan SM — Portfolio Backend
===================================
Lightweight Python server — no pip install needed, runs on any device.

HOW TO RUN:
  python server.py        (Windows)
  python3 server.py       (Mac / Linux)

Then open: http://localhost:8080

Every contact form submission is:
  1. Saved to messages.db (local database)
  2. Emailed to saminathanmurugu2007@gmail.com automatically
"""

import http.server
import json
import os
import smtplib
import sqlite3
import sys
import threading
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from urllib.parse import urlparse

PORT       = int(os.environ.get("PORT", 8080))
HOST       = "0.0.0.0"
HTML_FILE  = "saminathan-portfolio.html"
DB_FILE    = "messages.db"
GMAIL_USER = "saminathanmurugu2007@gmail.com"
GMAIL_PASS = "jowq wcmn jfxz rxec"
SMTP_HOST  = "smtp.gmail.com"
SMTP_PORT  = 587


def init_db():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT NOT NULL,
            email    TEXT NOT NULL,
            message  TEXT NOT NULL,
            received TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def save_message(name, email, message):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.execute(
        "INSERT INTO messages (name, email, message, received) VALUES (?,?,?,?)",
        (name, email, message, datetime.now().isoformat(timespec="seconds"))
    )
    conn.commit()
    row_id = cur.lastrowid
    conn.close()
    return row_id


def list_messages():
    conn = sqlite3.connect(DB_FILE)
    rows = conn.execute("SELECT id, name, email, received, message FROM messages ORDER BY id").fetchall()
    conn.close()
    if not rows:
        print("  (no messages yet)")
        return
    for r in rows:
        print(f"\n  [{r[0]}] {r[1]} <{r[2]}> — {r[3]}")
        print(f"       {r[4]}")


def send_gmail(name, sender_email, message):
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"]  = f"Portfolio Message from {name}"
        msg["From"]     = GMAIL_USER
        msg["To"]       = GMAIL_USER
        msg["Reply-To"] = sender_email

        plain = f"""New message from your portfolio!

Name:    {name}
Email:   {sender_email}
Time:    {datetime.now().strftime("%d %b %Y, %H:%M")}

Message:
{message}

---
Reply directly to: {sender_email}
"""

        html_body = f"""
<div style="font-family:'Courier New',monospace;background:#0a0a0f;color:#c8d0e0;padding:2rem;max-width:600px;">
  <div style="border-left:4px solid #00ff88;padding-left:1.5rem;margin-bottom:2rem;">
    <h2 style="color:#00ff88;font-size:1.2rem;margin:0 0 .5rem;">NEW PORTFOLIO MESSAGE</h2>
    <p style="color:#5a6270;font-size:12px;margin:0;">{datetime.now().strftime("%d %b %Y, %H:%M")}</p>
  </div>
  <table style="width:100%;border-collapse:collapse;margin-bottom:1.5rem;">
    <tr>
      <td style="color:#00e5ff;padding:.4rem 1rem .4rem 0;font-size:13px;">NAME</td>
      <td style="color:#eef0f5;font-size:13px;">{name}</td>
    </tr>
    <tr>
      <td style="color:#00e5ff;padding:.4rem 1rem .4rem 0;font-size:13px;">EMAIL</td>
      <td style="font-size:13px;"><a href="mailto:{sender_email}" style="color:#ff6b35;">{sender_email}</a></td>
    </tr>
  </table>
  <div style="background:#0f0f1a;border:1px solid #1e1e30;padding:1.2rem;margin-bottom:1.5rem;">
    <p style="color:#5a6270;font-size:11px;letter-spacing:2px;margin:0 0 .8rem;">MESSAGE</p>
    <p style="color:#eef0f5;font-size:14px;line-height:1.8;margin:0;">{message}</p>
  </div>
  <a href="mailto:{sender_email}" style="background:#00ff88;color:#000;padding:.6rem 1.4rem;text-decoration:none;font-weight:700;font-size:13px;">REPLY NOW</a>
</div>
"""
        msg.attach(MIMEText(plain, "plain"))
        msg.attach(MIMEText(html_body, "html"))

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(GMAIL_USER, GMAIL_PASS)
            server.sendmail(GMAIL_USER, GMAIL_USER, msg.as_string())

        print(f"  Email sent to {GMAIL_USER}")

    except smtplib.SMTPAuthenticationError:
        print("  Gmail auth failed — check your App Password")
    except Exception as e:
        print(f"  Email error: {e}")


class PortfolioHandler(http.server.BaseHTTPRequestHandler):

    def log_message(self, fmt, *args):
        ts = datetime.now().strftime("%H:%M:%S")
        print(f"  [{ts}] {self.address_string()} — {fmt % args}")

    def send_json(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(body))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path

        if path in ("/", "/index.html"):
            html_path = Path(HTML_FILE)
            if not html_path.exists():
                self.send_error(404, f"{HTML_FILE} not found in same folder")
                return
            body = html_path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", len(body))
            self.end_headers()
            self.wfile.write(body)

        elif path == "/api/health":
            self.send_json({"ok": True, "status": "running"})

        elif path == "/api/messages":
            conn = sqlite3.connect(DB_FILE)
            rows = conn.execute(
                "SELECT id, name, email, received, message FROM messages ORDER BY id DESC"
            ).fetchall()
            conn.close()
            msgs = [{"id": r[0], "name": r[1], "email": r[2], "received": r[3], "message": r[4]} for r in rows]
            self.send_json({"ok": True, "count": len(msgs), "messages": msgs})

        else:
            self.send_error(404)

    def do_POST(self):
        if urlparse(self.path).path != "/api/contact":
            self.send_error(404)
            return
        try:
            length  = int(self.headers.get("Content-Length", 0))
            body    = self.rfile.read(length)
            data    = json.loads(body)
            name    = str(data.get("name", "")).strip()
            email   = str(data.get("email", "")).strip()
            message = str(data.get("message", "")).strip()

            if not name or not email or not message:
                self.send_json({"ok": False, "error": "All fields are required"}, 400)
                return

            row_id = save_message(name, email, message)
            print(f"\n  New message #{row_id} from {name} <{email}>")
            threading.Thread(target=send_gmail, args=(name, email, message), daemon=True).start()
            self.send_json({"ok": True, "id": row_id})

        except json.JSONDecodeError:
            self.send_json({"ok": False, "error": "Invalid request"}, 400)
        except Exception as e:
            print(f"  Server error: {e}")
            self.send_json({"ok": False, "error": "Server error"}, 500)


def main():
    init_db()
    print("\n" + "="*50)
    print("  SAMINATHAN SM — PORTFOLIO SERVER")
    print("="*50)
    print(f"  Running at   http://localhost:{PORT}")
    print(f"  Emails to    {GMAIL_USER}")
    print(f"  Messages db  {DB_FILE}")
    print("  Press Ctrl+C to stop\n")
    server = http.server.HTTPServer((HOST, PORT), PortfolioHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Server stopped.")
        list_messages()
        sys.exit(0)


if __name__ == "__main__":
    main()
