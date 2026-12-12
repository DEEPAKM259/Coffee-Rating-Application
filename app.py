import json
import os
import re
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("COFFEE_DB_PATH", BASE_DIR / "coffee.sqlite3"))
INITIAL_COFFEES = (
    ("Espresso",),
    ("Cappuccino",),
    ("Flat White",),
    ("Latte",),
    ("Mocha",),
)


def connect(database_path=DB_PATH):
    connection = sqlite3.connect(database_path, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database(database_path=DB_PATH):
    connection = connect(database_path)
    try:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS items (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE,
                    votes INTEGER NOT NULL DEFAULT 0 CHECK (votes >= 0)
                )
                """
            )
            connection.executemany(
                "INSERT OR IGNORE INTO items (name) VALUES (?)",
                INITIAL_COFFEES,
            )
    finally:
        connection.close()


def list_items(database_path=DB_PATH):
    connection = connect(database_path)
    try:
        rows = connection.execute(
            "SELECT id, name, votes FROM items ORDER BY votes DESC, id ASC"
        ).fetchall()
    finally:
        connection.close()
    return [dict(row) for row in rows]


def vote_for_item(item_id, database_path=DB_PATH):
    connection = connect(database_path)
    try:
        with connection:
            cursor = connection.execute(
                "UPDATE items SET votes = votes + 1 WHERE id = ?",
                (item_id,),
            )
            if cursor.rowcount == 0:
                return None
            row = connection.execute(
                "SELECT id, name, votes FROM items WHERE id = ?",
                (item_id,),
            ).fetchone()
    finally:
        connection.close()
    return dict(row)


def create_server(host="127.0.0.1", port=8000, database_path=DB_PATH):
    class CoffeeRequestHandler(BaseHTTPRequestHandler):
        def send_json(self, status, payload):
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/items":
                self.send_json(200, list_items(database_path))
                return
            if path == "/":
                body = (BASE_DIR / "index.html").read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            self.send_error(404, "Not found")

        def do_POST(self):
            match = re.fullmatch(r"/items/(\d+)/vote", urlsplit(self.path).path)
            if match is None:
                self.send_error(404, "Not found")
                return

            item = vote_for_item(int(match.group(1)), database_path)
            if item is None:
                self.send_json(404, {"error": "Coffee not found"})
                return
            self.send_json(
                200,
                {"item": item, "items": list_items(database_path)},
            )

        def log_message(self, format, *args):
            print("%s - %s" % (self.address_string(), format % args))

    return ThreadingHTTPServer((host, port), CoffeeRequestHandler)


def main():
    initialize_database()
    server = create_server()
    print("Coffee Rating is running at http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Coffee Rating.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
