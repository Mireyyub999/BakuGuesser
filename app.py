import csv
import math
import os
import random
import sqlite3
from datetime import date, timedelta

from flask import Flask, g, jsonify, render_template, request, url_for

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, template_folder=os.path.join(BASE_DIR, "Templates"))
DB_PATH = os.path.join(BASE_DIR, "timeguesser.db")
ROUNDS_PER_GAME = 5
LOCATION_SCALE_KM = 2.0   # bütün şəkillər Bakıdadır -> şəhər miqyaslı xal (dünya üçün 1500 qoyun)

SCHEMA = """
CREATE TABLE IF NOT EXISTS photos (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    image_file  TEXT    NOT NULL UNIQUE,   -- file name inside static/photos/
    title       TEXT,
    true_year   INTEGER NOT NULL,          -- year the photo was taken
    lat         REAL    NOT NULL,          -- where it was taken
    lng         REAL    NOT NULL,
    place_name  TEXT,
    credit      TEXT,                      -- author / archive
    source_url  TEXT,                      -- page where you found it
    license     TEXT                       -- e.g. Public domain, CC BY-SA 4.0
);
"""


# ---------- database helpers ----------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH, timeout=15)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA busy_timeout = 15000")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    with app.app_context():
        db = get_db()
        try:
            db.executescript(SCHEMA)
            db.commit()
        except sqlite3.OperationalError:
            pass


# ---------- scoring ----------
def haversine_km(lat1, lng1, lat2, lng2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlmb = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def location_score(distance_km):
    # 5000 for a perfect pin, fades smoothly with distance (city scale, see LOCATION_SCALE_KM)
    return round(5000 * math.exp(-distance_km / LOCATION_SCALE_KM))


def year_score(diff_years):
    # 5000 for the exact year, -250 per year off
    return max(0, 5000 - 250 * diff_years)


def public_photo(row):
    """Only what the player is allowed to see. Never send year/coordinates here."""
    return {
        "id": row["id"],
        "image_url": url_for("static", filename=f"photos/{row['image_file']}"),
    }


# ---------- pages ----------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/Play.Html")
@app.route("/play.html")
def play():
    return render_template("Play.Html")


@app.route("/Daily.Html")
@app.route("/daily.html")
def daily():
    return render_template("Daily.Html")


@app.route("/Archive.Html")
@app.route("/archive.html")
def archive():
    return render_template("Archive.Html")


@app.route("/FriendChallenge.Html")
@app.route("/friendchallenge.html")
def friend_challenge():
    return render_template("FriendChallenge.Html")


# ---------- API ----------
@app.get("/api/rounds")
def api_rounds():
    """Random game: returns N photos (id + image url only)."""
    count = request.args.get("count", ROUNDS_PER_GAME, type=int) or ROUNDS_PER_GAME
    count = max(1, min(count, 10))
    rows = get_db().execute(
        "SELECT id, image_file FROM photos ORDER BY RANDOM() LIMIT ?", (count,)
    ).fetchall()
    return jsonify({"rounds": [public_photo(r) for r in rows]})


def daily_photo_ids(day: date):
    ids = [r["id"] for r in get_db().execute("SELECT id FROM photos ORDER BY id")]
    # same date -> same photos for everyone
    # (stays stable only as long as you don't delete photos from the table)
    return random.Random(day.isoformat()).sample(ids, min(ROUNDS_PER_GAME, len(ids)))


@app.get("/api/daily")
@app.get("/api/daily/<day>")
def api_daily(day=None):
    try:
        d = date.fromisoformat(day) if day else date.today()
    except ValueError:
        return jsonify({"error": "Use YYYY-MM-DD"}), 400
    if d > date.today() + timedelta(days=1):
        return jsonify({"error": "That day has not happened yet"}), 400

    ids = daily_photo_ids(d)
    if not ids:
        return jsonify({"rounds": []})
    marks = ",".join("?" * len(ids))
    rows = get_db().execute(
        f"SELECT id, image_file FROM photos WHERE id IN ({marks})", ids
    ).fetchall()
    by_id = {r["id"]: r for r in rows}
    return jsonify({"date": d.isoformat(), "rounds": [public_photo(by_id[i]) for i in ids]})


@app.post("/api/guess")
def api_guess():
    data = request.get_json(silent=True) or {}
    skipped = bool(data.get("skip"))  # time ran out and no pin was placed
    try:
        photo_id = int(data["photo_id"])
        g_year = int(data.get("year", 0))
        g_lat = None if skipped else float(data["lat"])
        g_lng = None if skipped else float(data["lng"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "photo_id, lat, lng, year are required"}), 400

    if not 1800 <= g_year <= 2100:
        return jsonify({"error": "Year must be between 1800 and 2100"}), 400

    if not skipped and not (-90 <= g_lat <= 90 and -180 <= g_lng <= 180):
        return jsonify({"error": "Invalid coordinates"}), 400

    row = get_db().execute("SELECT * FROM photos WHERE id = ?", (photo_id,)).fetchone()
    if row is None:
        return jsonify({"error": "Photo not found"}), 404

    if skipped:
        dist, diff, loc_pts, yr_pts = None, None, 0, 0
    else:
        dist = haversine_km(g_lat, g_lng, row["lat"], row["lng"])
        diff = abs(g_year - row["true_year"])
        loc_pts, yr_pts = location_score(dist), year_score(diff)

    return jsonify({
        "true_lat": row["lat"],
        "true_lng": row["lng"],
        "true_year": row["true_year"],
        "place_name": row["place_name"],
        "title": row["title"],
        "credit": row["credit"],
        "source_url": row["source_url"],
        "skipped": skipped,
        "distance_km": None if dist is None else round(dist, 1),
        "year_diff": diff,
        "location_score": loc_pts,
        "year_score": yr_pts,
        "score": loc_pts + yr_pts,
    })


def seed_if_empty():
    """If the photos table is empty, load photos.csv so the game always has rounds."""
    csv_path = os.path.join(BASE_DIR, "photos.csv")
    if not os.path.exists(csv_path):
        return
    with app.app_context():
        db = get_db()
        try:
            if db.execute("SELECT COUNT(*) FROM photos").fetchone()[0] > 0:
                return
            with open(csv_path, newline="", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    db.execute(
                        """INSERT OR IGNORE INTO photos (image_file, title, true_year, lat, lng,
                           place_name, credit, source_url, license) VALUES (?,?,?,?,?,?,?,?,?)""",
                        (r["image_file"], r["title"], int(r["year"]), float(r["lat"]), float(r["lng"]),
                         r["place_name"], r["credit"], r["source_url"], r["license"]),
                    )
            db.commit()
        except sqlite3.OperationalError:
            pass


init_db()        # creates the tables if they do not exist yet
seed_if_empty()  # fills them from photos.csv if empty

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
