
import sqlite3
from pathlib import Path


# Database location
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "data" / "media_reviews.db"


# Create database connection
def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Wait up to 10 seconds if another process is writing to the database.
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# Create database tables
def initialize_database():

    connection = get_connection()

    try:

        # Users
        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE
            )
        """)

        # Common media information
        connection.execute("""
            CREATE TABLE IF NOT EXISTS media (
                media_id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                media_type TEXT NOT NULL
                    CHECK(media_type IN ('movie', 'web_show', 'song')),
                genre TEXT NOT NULL,
                release_year INTEGER NOT NULL,
                description TEXT
            )
        """)

        # Movies
        connection.execute("""
            CREATE TABLE IF NOT EXISTS movies (
                media_id INTEGER PRIMARY KEY,
                director TEXT NOT NULL,
                runtime_minutes INTEGER NOT NULL,
                FOREIGN KEY (media_id) REFERENCES media(media_id)
                    ON DELETE CASCADE
            )
        """)

        # Web shows
        connection.execute("""
            CREATE TABLE IF NOT EXISTS web_shows (
                media_id INTEGER PRIMARY KEY,
                creator TEXT NOT NULL,
                seasons INTEGER NOT NULL,
                episodes INTEGER NOT NULL,
                FOREIGN KEY (media_id) REFERENCES media(media_id)
                    ON DELETE CASCADE
            )
        """)

        # Songs
        connection.execute("""
            CREATE TABLE IF NOT EXISTS songs (
                media_id INTEGER PRIMARY KEY,
                artist TEXT NOT NULL,
                album TEXT,
                duration_seconds INTEGER NOT NULL,
                FOREIGN KEY (media_id) REFERENCES media(media_id)
                    ON DELETE CASCADE
            )
        """)

        # Reviews
        connection.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                review_id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                media_id INTEGER NOT NULL,
                rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                review_text TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(user_id, media_id),

                FOREIGN KEY (user_id) REFERENCES users(user_id)
                    ON DELETE CASCADE,

                FOREIGN KEY (media_id) REFERENCES media(media_id)
                    ON DELETE CASCADE
            )
        """)

        # User favourites
        connection.execute("""
            CREATE TABLE IF NOT EXISTS favourites (
                favourite_id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                media_id INTEGER NOT NULL,

                UNIQUE(user_id, media_id),

                FOREIGN KEY (user_id) REFERENCES users(user_id)
                    ON DELETE CASCADE,

                FOREIGN KEY (media_id) REFERENCES media(media_id)
                    ON DELETE CASCADE
            )
        """)

        # Alerts waiting to be shown to users
        connection.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                notification_id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                review_id INTEGER NOT NULL,
                is_read INTEGER NOT NULL DEFAULT 0,

                UNIQUE(user_id, review_id),

                FOREIGN KEY (user_id) REFERENCES users(user_id)
                    ON DELETE CASCADE,

                FOREIGN KEY (review_id) REFERENCES reviews(review_id)
                    ON DELETE CASCADE
            )
        """)

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()
