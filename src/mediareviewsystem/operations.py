from mediareviewsystem.database import get_connection
from mediareviewsystem.factory import create_media
from mediareviewsystem.notifications import notify_new_review
from mediareviewsystem.cache import (
    get_cached_reviews,
    cache_reviews,
    clear_cached_reviews
)

# ---------------- USER OPERATIONS ----------------

def add_user(username, email):
    username = username.strip()
    email = email.strip()

    if not username:
        raise ValueError("Username cannot be empty.")

    if "@" not in email:
        raise ValueError("Please enter a valid email address.")

    connection = get_connection()

    try:
        cursor = connection.execute(
            "INSERT INTO users (username, email) VALUES (?, ?)",
            (username, email)
        )
        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


def get_user(user_id):
    connection = get_connection()

    try:
        return connection.execute(
            "SELECT * FROM users WHERE user_id = ?",
            (user_id,)
        ).fetchone()

    finally:
        connection.close()

def list_users():
    """Return every user with the number of reviews they have written."""
    connection = get_connection()

    try:
        return connection.execute(
            """
            SELECT users.user_id, users.username, COUNT(reviews.review_id)
            FROM users
            LEFT JOIN reviews ON reviews.user_id = users.user_id
            GROUP BY users.user_id
            ORDER BY users.user_id
            """
        ).fetchall()

    finally:
        connection.close()

# ---------------- MEDIA OPERATIONS ----------------

def add_media(media_type, details):
    media = create_media(media_type, details)
    connection = get_connection()

    try:
        existing = connection.execute(
            """
            SELECT media_id FROM media
            WHERE LOWER(title) = LOWER(?)
            AND media_type = ? AND release_year = ?
            """,
            (media.title, media_type, media.release_year)
        ).fetchone()

        if existing:
            raise ValueError(
                f"'{media.title}' already exists with media ID {existing[0]}."
            )

        cursor = connection.execute(
            """
            INSERT INTO media
            (title, media_type, genre, release_year, description)
            VALUES (?, ?, ?, ?, ?)
            """,
            (media.title, media_type, media.genre,
             media.release_year, media.description)
        )

        media_id = cursor.lastrowid

        if media_type == "movie":
            connection.execute(
                """
                INSERT INTO movies
                (media_id, director, runtime_minutes)
                VALUES (?, ?, ?)
                """,
                (media_id, media.director, media.runtime_minutes)
            )

        elif media_type == "web_show":
            connection.execute(
                """
                INSERT INTO web_shows
                (media_id, creator, seasons, episodes)
                VALUES (?, ?, ?, ?)
                """,
                (media_id, media.creator, media.seasons, media.episodes)
            )

        else:
            connection.execute(
                """
                INSERT INTO songs
                (media_id, artist, album, duration_seconds)
                VALUES (?, ?, ?, ?)
                """,
                (media_id, media.artist, media.album, media.duration_seconds)
            )

        connection.commit()
        return media_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_media(media_id):
    connection = get_connection()

    try:
        media = connection.execute(
            "SELECT * FROM media WHERE media_id = ?",
            (media_id,)
        ).fetchone()

        if media is None:
            return None

        if media[2] == "movie":
            details = connection.execute(
                "SELECT * FROM movies WHERE media_id = ?",
                (media_id,)
            ).fetchone()

        elif media[2] == "web_show":
            details = connection.execute(
                "SELECT * FROM web_shows WHERE media_id = ?",
                (media_id,)
            ).fetchone()

        else:
            details = connection.execute(
                "SELECT * FROM songs WHERE media_id = ?",
                (media_id,)
            ).fetchone()

        return media, details

    finally:
        connection.close()


def list_media():
    connection = get_connection()

    try:
        return connection.execute(
            "SELECT * FROM media ORDER BY title"
        ).fetchall()

    finally:
        connection.close()


def search_media(title):
    connection = get_connection()

    try:
        return connection.execute(
            "SELECT * FROM media WHERE title LIKE ?",
            (f"%{title}%",)
        ).fetchall()

    finally:
        connection.close()

# ---------------- REVIEW OPERATIONS ----------------

def add_review(user_id, media_id, rating, review_text=""):
    connection = get_connection()
    try:
        cursor = connection.execute(
            """
            INSERT INTO reviews
            (user_id, media_id, rating, review_text)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, media_id, rating, review_text)
        )
        review_id = cursor.lastrowid

        # Observer Pattern: alert users who favourited this media.
        notify_new_review(connection, review_id, media_id, user_id)

        # The review and its alerts are saved together.
        connection.commit()

        # Remove old cached reviews
        clear_cached_reviews(media_id)
        return review_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def update_review(user_id, media_id, rating, review_text=""):
    connection = get_connection()
    try:
        cursor = connection.execute(
            """
            UPDATE reviews
            SET rating = ?, review_text = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE user_id = ? AND media_id = ?
            """,
            (rating, review_text, user_id, media_id)
        )
        connection.commit()

        # Remove old cached reviews if an update happened
        if cursor.rowcount > 0:
            clear_cached_reviews(media_id)
        return cursor.rowcount

    finally:
        connection.close()


def get_media_reviews(media_id):
    # Step 1: Check Redis first
    cached_reviews = get_cached_reviews(media_id)
    if cached_reviews is not None:
        return [tuple(review) for review in cached_reviews]

    # Step 2: If not cached, fetch from SQLite
    connection = get_connection()

    try:
        reviews = connection.execute(
            """
            SELECT users.username, reviews.rating, reviews.review_text
            FROM reviews
            JOIN users ON reviews.user_id = users.user_id
            WHERE reviews.media_id = ?
            """,
            (media_id,)
        ).fetchall()

        # Step 3: Store the result in Redis
        cache_reviews(media_id, reviews)
        return reviews

    finally:
        connection.close()


def get_top_rated_media():
    connection = get_connection()

    try:
        return connection.execute(
            """
            SELECT media.title, ROUND(AVG(reviews.rating), 2), COUNT(*)
            FROM media
            JOIN reviews ON media.media_id = reviews.media_id
            GROUP BY media.media_id
            ORDER BY AVG(reviews.rating) DESC, COUNT(*) DESC
            """
        ).fetchall()

    finally:
        connection.close()

# ---------------- FAVOURITE OPERATIONS ----------------

def add_favourite(user_id, media_id):
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT OR IGNORE INTO favourites (user_id, media_id)
            VALUES (?, ?)
            """,
            (user_id, media_id)
        )

        connection.commit()

        # 1 means it was added, 0 means it was already a favourite.
        return cursor.rowcount

    finally:
        connection.close()


def remove_favourite(user_id, media_id):
    connection = get_connection()

    try:
        cursor = connection.execute(
            "DELETE FROM favourites WHERE user_id = ? AND media_id = ?",
            (user_id, media_id)
        )

        connection.commit()
        return cursor.rowcount

    finally:
        connection.close()


def get_favourites(user_id):
    connection = get_connection()

    try:
        return connection.execute(
            """
            SELECT media.media_id, media.title, media.media_type
            FROM favourites
            JOIN media ON favourites.media_id = media.media_id
            WHERE favourites.user_id = ?
            """,
            (user_id,)
        ).fetchall()

    finally:
        connection.close()

# ---------------- RECOMMENDATIONS ----------------

def get_recommendations(user_id):
    connection = get_connection()

    try:
        return connection.execute(
            """
            SELECT media_id, title, media_type, genre
            FROM media
            WHERE genre IN (
                SELECT media.genre
                FROM reviews
                JOIN media ON reviews.media_id = media.media_id
                WHERE reviews.user_id = ? AND reviews.rating >= 4
            )
            AND media_id NOT IN (
                SELECT media_id
                FROM reviews
                WHERE user_id = ?
            )
            ORDER BY title
            """,
            (user_id, user_id)
        ).fetchall()

    finally:
        connection.close()
