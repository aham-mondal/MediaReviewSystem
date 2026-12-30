import argparse
import csv

from concurrent.futures import ThreadPoolExecutor
from mediareviewsystem.database import initialize_database
from mediareviewsystem import operations
from mediareviewsystem.notifications import check_notifications

# ---------------- MEDIA FUNCTIONS ----------------

def list_media():
    media_items = operations.list_media()

    if not media_items:
        print("No media available.")
        return

    for item in media_items:
        print(item)


def search_media(title):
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
    operations.add_favourite(user_id, media_id)
    print("Media added to favourites.")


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
        print("No recommendations available.")
        return

    for item in results:
        print(item)


# ---------------- MAIN FUNCTION ----------------

def main():
    parser = argparse.ArgumentParser(
        description="Media Review System"
    )

    parser.add_argument("--list", action="store_true")
    parser.add_argument("--search", type=str)

    parser.add_argument(
        "--register",
        nargs=2,
        metavar=("USERNAME", "EMAIL")
    )

    parser.add_argument(
        "--review",
        nargs=3,
        metavar=("MEDIA_ID", "RATING", "COMMENT")
    )

    parser.add_argument(
        "--update-review",
        nargs=3,
        metavar=("MEDIA_ID", "RATING", "COMMENT")
    )

    parser.add_argument("--user-id", type=int)
    parser.add_argument("--bulk-review", type=str)
    parser.add_argument("--top-rated", action="store_true")
    parser.add_argument("--recommend", type=int)
    parser.add_argument("--notification", type=int)
    parser.add_argument("--reviews", type=int)

    parser.add_argument("--favourite", type=int)
    parser.add_argument("--unfavourite", type=int)
    parser.add_argument("--favourites", type=int)

    args = parser.parse_args()

    initialize_database()

    if args.list:
        list_media()

    elif args.search:
        search_media(args.search)

    elif args.register:
        register_user(args.register[0], args.register[1])

    elif args.review:
        if args.user_id is None:
            parser.error("--review requires --user-id")

        media_id = int(args.review[0])
        rating = int(args.review[1])
        comment = args.review[2]

        submit_review(media_id, rating, comment, args.user_id)

    elif args.update_review:
        if args.user_id is None:
            parser.error("--update-review requires --user-id")

        media_id = int(args.update_review[0])
        rating = int(args.update_review[1])
        comment = args.update_review[2]

        update_review(media_id, rating, comment, args.user_id)

    elif args.bulk_review:
        if args.user_id is None:
            parser.error("--bulk-review requires --user-id")

        bulk_review(args.bulk_review, args.user_id)

    elif args.top_rated:
        show_top_rated()

    elif args.recommend is not None:
        recommend(args.recommend)

    elif args.favourite is not None:
        if args.user_id is None:
            parser.error("--favourite requires --user-id")

        add_favourite(args.favourite, args.user_id)

    elif args.unfavourite is not None:
        if args.user_id is None:
            parser.error("--unfavourite requires --user-id")

        remove_favourite(args.unfavourite, args.user_id)

    elif args.favourites is not None:
        show_favourites(args.favourites)

    elif args.notification is not None:
        check_notifications(args.notification)

    elif args.reviews is not None:
        show_reviews(args.reviews)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
