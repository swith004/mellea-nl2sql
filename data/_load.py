import csv
import sqlite3
import urllib.request
import zipfile
from pathlib import Path

DATA_DIR = Path("data")
EXTRACT_DIR = DATA_DIR / "ml-25m"
ZIP_PATH = DATA_DIR / "ml-25m.zip"
DB_PATH = DATA_DIR / "ml-25m.db"
ML_25M_URL = "https://files.grouplens.org/datasets/movielens/ml-25m.zip"


def download_and_extract() -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not ZIP_PATH.exists():
        print(f"Downloading MovieLens 25M from {ML_25M_URL}...")
        urllib.request.urlretrieve(ML_25M_URL, ZIP_PATH)
    else:
        print(f"Using existing archive: {ZIP_PATH}")

    extracted_marker = EXTRACT_DIR / "ratings.csv"
    if not extracted_marker.exists():
        print(f"Extracting {ZIP_PATH} to {DATA_DIR}...")
        with zipfile.ZipFile(ZIP_PATH, "r") as zf:
            zf.extractall(DATA_DIR)
    else:
        print(f"Using existing extracted files in {EXTRACT_DIR}")

    return EXTRACT_DIR


def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        DROP TABLE IF EXISTS movies;
        DROP TABLE IF EXISTS ratings;
        DROP TABLE IF EXISTS tags;
        DROP TABLE IF EXISTS links;

        CREATE TABLE movies (
            movieId INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            genres TEXT NOT NULL
        );

        CREATE TABLE ratings (
            userId INTEGER NOT NULL,
            movieId INTEGER NOT NULL,
            rating REAL NOT NULL,
            timestamp INTEGER NOT NULL
        );

        CREATE TABLE tags (
            userId INTEGER NOT NULL,
            movieId INTEGER NOT NULL,
            tag TEXT,
            timestamp INTEGER NOT NULL
        );

        CREATE TABLE links (
            movieId INTEGER PRIMARY KEY,
            imdbId TEXT,
            tmdbId INTEGER
        );
        """
    )
    conn.commit()


def load_movies(conn: sqlite3.Connection, src_dir: Path) -> int:
    path = src_dir / "movies.csv"
    rows = []
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append((int(r["movieId"]), r["title"], r["genres"]))
    conn.executemany("INSERT INTO movies (movieId, title, genres) VALUES (?, ?, ?)", rows)
    conn.commit()
    return len(rows)


def load_ratings(conn: sqlite3.Connection, src_dir: Path) -> int:
    path = src_dir / "ratings.csv"
    batch_size = 250_000
    total = 0
    batch = []
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            batch.append(
                (int(r["userId"]), int(r["movieId"]), float(r["rating"]), int(r["timestamp"]))
            )
            if len(batch) >= batch_size:
                conn.executemany(
                    "INSERT INTO ratings (userId, movieId, rating, timestamp) VALUES (?, ?, ?, ?)",
                    batch,
                )
                conn.commit()
                total += len(batch)
                batch.clear()
    if batch:
        conn.executemany(
            "INSERT INTO ratings (userId, movieId, rating, timestamp) VALUES (?, ?, ?, ?)",
            batch,
        )
        conn.commit()
        total += len(batch)
    return total


def load_tags(conn: sqlite3.Connection, src_dir: Path) -> int:
    path = src_dir / "tags.csv"
    batch_size = 100_000
    total = 0
    batch = []
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            ts = int(float(r["timestamp"])) if r["timestamp"] else 0
            batch.append((int(r["userId"]), int(r["movieId"]), r["tag"], ts))
            if len(batch) >= batch_size:
                conn.executemany(
                    "INSERT INTO tags (userId, movieId, tag, timestamp) VALUES (?, ?, ?, ?)",
                    batch,
                )
                conn.commit()
                total += len(batch)
                batch.clear()
    if batch:
        conn.executemany(
            "INSERT INTO tags (userId, movieId, tag, timestamp) VALUES (?, ?, ?, ?)",
            batch,
        )
        conn.commit()
        total += len(batch)
    return total


def load_links(conn: sqlite3.Connection, src_dir: Path) -> int:
    path = src_dir / "links.csv"
    rows = []
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            tmdb_val = int(float(r["tmdbId"])) if r["tmdbId"] else None
            rows.append((int(r["movieId"]), r["imdbId"], tmdb_val))
    conn.executemany("INSERT INTO links (movieId, imdbId, tmdbId) VALUES (?, ?, ?)", rows)
    conn.commit()
    return len(rows)


def create_indexes(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE INDEX IF NOT EXISTS idx_movies_title ON movies(title);
        CREATE INDEX IF NOT EXISTS idx_movies_genres ON movies(genres);
        CREATE INDEX IF NOT EXISTS idx_ratings_movieId ON ratings(movieId);
        CREATE INDEX IF NOT EXISTS idx_ratings_userId ON ratings(userId);
        CREATE INDEX IF NOT EXISTS idx_ratings_rating ON ratings(rating);
        CREATE INDEX IF NOT EXISTS idx_ratings_timestamp ON ratings(timestamp);
        CREATE INDEX IF NOT EXISTS idx_tags_movieId ON tags(movieId);
        CREATE INDEX IF NOT EXISTS idx_tags_userId ON tags(userId);
        CREATE INDEX IF NOT EXISTS idx_tags_tag ON tags(tag);
        """
    )
    conn.commit()


def main() -> None:
    src_dir = download_and_extract()
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    try:
        create_schema(conn)
        n_movies = load_movies(conn, src_dir)
        print(f"Loaded movies: {n_movies}")
        n_ratings = load_ratings(conn, src_dir)
        print(f"Loaded ratings: {n_ratings}")
        n_tags = load_tags(conn, src_dir)
        print(f"Loaded tags: {n_tags}")
        n_links = load_links(conn, src_dir)
        print(f"Loaded links: {n_links}")
        print("Creating indexes...")
        create_indexes(conn)
        print(f"Done. SQLite database written to {DB_PATH}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
