"""Load photos.csv into the database.

Usage (inside your venv, from the flask_project folder):
    python seed.py            # add / update the photos listed in photos.csv
    python seed.py --reset    # delete ALL photos from the database first

Safe to run again: photos already in the table (same image_file) are updated,
new ones are added.
"""
import csv
import os
import sys

from app import BASE_DIR, app, get_db, init_db

CSV_FILE = os.path.join(BASE_DIR, "photos.csv")
PHOTO_DIR = os.path.join(BASE_DIR, "static", "photos")


def main():
    init_db()
    added, updated, missing = 0, 0, []

    with app.app_context(), open(CSV_FILE, newline="", encoding="utf-8") as f:
        db = get_db()
        if "--reset" in sys.argv:
            db.execute("DELETE FROM photos")
            print("Old photos removed.")
        for row in csv.DictReader(f):
            if not os.path.exists(os.path.join(PHOTO_DIR, row["image_file"])):
                missing.append(row["image_file"])

            exists = db.execute(
                "SELECT 1 FROM photos WHERE image_file = ?", (row["image_file"],)
            ).fetchone()

            values = (
                row["title"], int(row["year"]), float(row["lat"]), float(row["lng"]),
                row["place_name"], row["credit"], row["source_url"], row["license"],
                row["image_file"],
            )
            if exists:
                db.execute(
                    """UPDATE photos SET title=?, true_year=?, lat=?, lng=?, place_name=?,
                       credit=?, source_url=?, license=? WHERE image_file=?""",
                    values,
                )
                updated += 1
            else:
                db.execute(
                    """INSERT INTO photos (title, true_year, lat, lng, place_name,
                       credit, source_url, license, image_file)
                       VALUES (?,?,?,?,?,?,?,?,?)""",
                    values,
                )
                added += 1
        db.commit()

    print(f"Added {added}, updated {updated}.")
    if missing:
        print("WARNING - these image files are not in static/photos/:")
        for name in missing:
            print("  ", name)


if __name__ == "__main__":
    main()
