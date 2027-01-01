import argparse
import csv
import sqlite3
import sys

from concurrent.futures import ThreadPoolExecutor
from mediareviewsystem.database import initialize_database
from mediareviewsystem import operations
from mediareviewsystem.notifications import check_notifications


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
    """Use the given user ID, or ask for one. The user must exist."""
    if user_id is None:
        user_id = to_int(input("Enter your user ID: "), "User ID")

    if operations.get_user(user_id) is None:
        raise ValueError(
            f"User {user_id} does not exist. Register first with --register."
        )

    return user_id


# ---------------- MEDIA FUNCTIONS ----------------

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


def process_review_row(row, user_id):
    try:
        media_id = int(row["media_id"])
        rating = int(row["rating"])
        comment = row.get("comment", "")

    except (ValueError, KeyError) as error:
        return f"Invalid CSV row {row}: {error}"

    try:
        operations.add_review(
            user_id,
            media_id,
            rating,
            comment
        )

        return f"Review added for media ID {media_id}"

    except Exception as error:
        return f"Could not add review for media ID {media_id}: {error}"


def bulk_review(file_name, user_id):
    try:
        with open(file_name, "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            rows = list(reader)

    except FileNotFoundError:
        print(f"File not found: {file_name}")
        return

    if not rows:
        print("CSV file is empty.")
        return

    # Process review rows using a maximum of five workers.
    with ThreadPoolExecutor(max_workers=5) as executor:
        results = executor.map(
            process_review_row,
            rows,
            [user_id] * len(rows)
        )

        for result in results:
            print(result)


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
