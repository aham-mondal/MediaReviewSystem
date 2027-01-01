import argparse
import csv
import sqlite3
import sys
import threading

from concurrent.futures import ThreadPoolExecutor
from mediareviewsystem.database import initialize_database
from mediareviewsystem import operations
from mediareviewsystem.notifications import (
    check_notifications,
    show_user_notifications
)


# ---------------- HELPER FUNCTIONS ----------------

def to_int(value, name):
    """Convert text to a whole number, or explain what was wrong."""
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a whole number.")


def friendly_error(error):
    """Turn a database error into a message the user can understand."""
    message = str(error)

    if "users.username" in message:
        return "That username is already taken."
    if "users.email" in message:
        return "That email is already registered."
    if "reviews.user_id" in message:
        return "You have already reviewed this media. Use --update-review instead."
    if "rating" in message:
        return "Rating must be between 1 and 5."
    if "FOREIGN KEY" in message:
        return "That user ID or media ID does not exist."

    return f"Database error: {message}"


def get_user_id(user_id=None):
    """Use the given user ID, or ask for one. The user must exist.

    Any unread alerts for that user are shown at the same time.
    """
    if user_id is None:
        user_id = to_int(input("Enter your user ID: "), "User ID")

    if operations.get_user(user_id) is None:
        raise ValueError(
            f"User {user_id} does not exist. Register first with --register."
        )

    show_user_notifications(user_id)
    return user_id


# Questions asked by --add-media.
COMMON_FIELDS = ["title", "genre", "release_year", "description"]
TYPE_FIELDS = {
    "movie": ["director", "runtime_minutes"],
    "web_show": ["creator", "seasons", "episodes"],
    "song": ["artist", "album", "duration_seconds"]
}


# ---------------- MEDIA FUNCTIONS ----------------

def add_media(media_type):
    details = {}

    for field in COMMON_FIELDS + TYPE_FIELDS[media_type]:
        details[field] = input(f"{field}: ")

    media_id = operations.add_media(media_type, details)
    print(f"Media added successfully! Media ID: {media_id}")

def list_media():
    media_items = operations.list_media()

    if not media_items:
        print("No media available.")
        return

    for item in media_items:
        print(item)


def search_media(title):
    if not title.strip():
        raise ValueError("Search text cannot be empty.")

    results = operations.search_media(title)

    if not results:
        print("No matching media found.")
        return

    for item in results:
        print(item)


# ---------------- USER FUNCTIONS ----------------

def register_user(username, email):
    user_id = operations.add_user(username, email)
    print(f"User registered successfully! User ID: {user_id}")


def list_users():
    users = operations.list_users()

    if not users:
        print("No users registered.")
        return

    for user_id, username, review_count in users:
        print(f"User {user_id}: {username} ({review_count} reviews)")


# ---------------- REVIEW FUNCTIONS ----------------

def submit_review(media_id, rating, comment, user_id):
    review_id = operations.add_review(
        user_id, media_id, rating, comment
    )

    print(f"Review submitted successfully! Review ID: {review_id}")


def update_review(media_id, rating, comment, user_id):
    result = operations.update_review(
        user_id, media_id, rating, comment
    )

    if result:
        print("Review updated successfully.")
    else:
        print("No existing review found for this user and media.")


def process_review_row(line_number, row, user_id):
    """Add one CSV row as a review. Runs inside a worker thread."""
    worker = threading.current_thread().name

    try:
        if None in row:
            raise ValueError("Too many values. Put quotes around a comment with commas.")

        media_id = to_int(row.get("media_id"), "media_id")
        rating = to_int(row.get("rating"), "rating")
        comment = (row.get("comment") or "").strip()

        operations.add_review(user_id, media_id, rating, comment)

        message = f"review added for media ID {media_id}"
        return True, f"[{worker}] Line {line_number}: {message}"

    except ValueError as error:
        return False, f"[{worker}] Line {line_number}: {error}"

    except sqlite3.Error as error:
        return False, f"[{worker}] Line {line_number}: {friendly_error(error)}"


def read_review_file(file_name):
    """Read the CSV file and return a list of (line number, row) pairs."""
    # utf-8-sig also handles files saved by Excel.
    with open(file_name, "r", newline="", encoding="utf-8-sig") as file:
        # skipinitialspace allows "media_id, rating, comment".
        reader = csv.DictReader(file, skipinitialspace=True)
        columns = reader.fieldnames or []

        if "media_id" not in columns or "rating" not in columns:
            raise ValueError(
                "The first line of the CSV file must be: media_id,rating,comment"
            )

        return [(reader.line_num, row) for row in reader]


def remove_repeated_media(rows):
    """Keep only the first row for each media ID.

    Threads finish in any order, so without this we could not know
    which of two rows for the same media would be saved.
    """
    unique_rows = []
    seen_media_ids = set()

    for line_number, row in rows:
        media_id = (row.get("media_id") or "").strip()

        if media_id and media_id in seen_media_ids:
            print(f"Line {line_number}: skipped, media ID {media_id} "
                  "appears earlier in the file.")
            continue

        seen_media_ids.add(media_id)
        unique_rows.append((line_number, row))

    return unique_rows


def bulk_review(file_name, user_id):
    rows = read_review_file(file_name)

    if not rows:
        print("CSV file has no reviews.")
        return

    unique_rows = remove_repeated_media(rows)
    added = 0

    # Process review rows using a maximum of five worker threads.
    with ThreadPoolExecutor(max_workers=5,
                            thread_name_prefix="worker") as executor:
        futures = [
            executor.submit(process_review_row, line_number, row, user_id)
            for line_number, row in unique_rows
        ]

        # Results are printed in the same order as the file.
        for future in futures:
            success, message = future.result()
            print(message)

            if success:
                added += 1

    print(f"Finished: {added} added, {len(rows) - added} not added.")


def show_reviews(media_id):
    if operations.get_media(media_id) is None:
        raise ValueError(f"Media ID {media_id} does not exist.")

    reviews = operations.get_media_reviews(media_id)

    if not reviews:
        print("No reviews available.")
        return

    for review in reviews:
        print(review)


def show_top_rated():
    results = operations.get_top_rated_media()

    if not results:
        print("No ratings available.")
        return

    for item in results:
        print(item)


# ---------------- FAVOURITE FUNCTIONS ----------------

def add_favourite(media_id, user_id):
    if operations.add_favourite(user_id, media_id):
        print("Media added to favourites.")
    else:
        print("This media is already in your favourites.")


def remove_favourite(media_id, user_id):
    result = operations.remove_favourite(user_id, media_id)

    if result:
        print("Media removed from favourites.")
    else:
        print("This media was not in the user's favourites.")


def show_favourites(user_id):
    favourites = operations.get_favourites(user_id)

    if not favourites:
        print("No favourite media found.")
        return

    for item in favourites:
        print(item)


# ---------------- RECOMMENDATIONS ----------------

def recommend(user_id):
    results = operations.get_recommendations(user_id)

    if not results:
        print("No recommendations yet. Rate some media 4 or 5 first.")
        return

    for item in results:
        print(item)


# ---------------- COMMAND-LINE ARGUMENTS ----------------

def build_parser():
    parser = argparse.ArgumentParser(description="Media Review System")

    # Only one command can be used at a time.
    commands = parser.add_mutually_exclusive_group()

    commands.add_argument("--list", action="store_true",
                          help="show all media")
    commands.add_argument("--search", metavar="TITLE",
                          help="search media by title")
    commands.add_argument("--add-media", choices=list(TYPE_FIELDS),
                          help="add a movie, web show or song")
    commands.add_argument("--users", action="store_true",
                          help="show all users")
    commands.add_argument("--register", nargs=2,
                          metavar=("USERNAME", "EMAIL"),
                          help="add a new user")
    commands.add_argument("--review", nargs=3,
                          metavar=("MEDIA_ID", "RATING", "COMMENT"),
                          help="add a review")
    commands.add_argument("--update-review", nargs=3,
                          metavar=("MEDIA_ID", "RATING", "COMMENT"),
                          help="change your review")
    commands.add_argument("--bulk-review", metavar="FILE_NAME",
                          help="add reviews from a CSV file")
    commands.add_argument("--reviews", type=int, metavar="MEDIA_ID",
                          help="show reviews of a media item")
    commands.add_argument("--top-rated", action="store_true",
                          help="show media by average rating")
    commands.add_argument("--recommend", type=int, metavar="USER_ID",
                          help="show recommendations for a user")
    commands.add_argument("--favourite", type=int, metavar="MEDIA_ID",
                          help="add a favourite")
    commands.add_argument("--unfavourite", type=int, metavar="MEDIA_ID",
                          help="remove a favourite")
    commands.add_argument("--favourites", type=int, metavar="USER_ID",
                          help="show a user's favourites")
    commands.add_argument("--notification", type=int, metavar="MEDIA_ID",
                          help="show alerts for a media item")

    parser.add_argument("--user-id", type=int,
                        help="your user ID (you are asked if left out)")

    return parser


def run_command(args, parser):
    if args.list:
        list_media()

    elif args.search is not None:
        search_media(args.search)

    elif args.add_media:
        add_media(args.add_media)

    elif args.users:
        list_users()

    elif args.register:
        register_user(args.register[0], args.register[1])

    elif args.review:
        media_id = to_int(args.review[0], "Media ID")
        rating = to_int(args.review[1], "Rating")
        user_id = get_user_id(args.user_id)
        submit_review(media_id, rating, args.review[2], user_id)

    elif args.update_review:
        media_id = to_int(args.update_review[0], "Media ID")
        rating = to_int(args.update_review[1], "Rating")
        user_id = get_user_id(args.user_id)
        update_review(media_id, rating, args.update_review[2], user_id)

    elif args.bulk_review:
        bulk_review(args.bulk_review, get_user_id(args.user_id))

    elif args.reviews is not None:
        show_reviews(args.reviews)

    elif args.top_rated:
        show_top_rated()

    elif args.recommend is not None:
        recommend(get_user_id(args.recommend))

    elif args.favourite is not None:
        add_favourite(args.favourite, get_user_id(args.user_id))

    elif args.unfavourite is not None:
        remove_favourite(args.unfavourite, get_user_id(args.user_id))

    elif args.favourites is not None:
        show_favourites(get_user_id(args.favourites))

    elif args.notification is not None:
        check_notifications(args.notification)

    else:
        parser.print_help()


# ---------------- MAIN FUNCTION ----------------

def main():
    parser = build_parser()
    args = parser.parse_args()

    initialize_database()

    # All errors are handled here, so the user never sees a traceback.
    try:
        run_command(args, parser)

    except sqlite3.Error as error:
        print(friendly_error(error))
        sys.exit(1)

    except (ValueError, OSError) as error:
        print(f"Error: {error}")
        sys.exit(1)

    except (EOFError, KeyboardInterrupt):
        print("\nCancelled.")
        sys.exit(1)


if __name__ == "__main__":
    main()
