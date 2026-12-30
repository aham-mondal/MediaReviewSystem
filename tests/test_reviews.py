import pytest
import sqlite3

from mediareviewsystem.operations import (
    add_user,
    add_media,
    add_review,
    update_review,
    get_media_reviews,
    get_top_rated_media
)
from mediareviewsystem.operations import (
    add_favourite,
    remove_favourite,
    get_favourites
)

from mediareviewsystem.notifications import check_notifications
from concurrent.futures import ThreadPoolExecutor

@pytest.fixture
def review_setup(test_db):
    alice_id = add_user("Alice", "alice@example.com")
    bob_id = add_user("Bob", "bob@example.com")

    media_id = add_media(
        "movie",
        {
            "title": "Interstellar",
            "genre": "Sci-Fi",
            "release_year": 2014,
            "description": "A journey through space and time.",
            "director": "Christopher Nolan",
            "runtime_minutes": 169
        }
    )

    return alice_id, bob_id, media_id


def test_add_review(review_setup):
    alice_id, _, media_id = review_setup

    review_id = add_review(
        alice_id,
        media_id,
        5,
        "Excellent movie!"
    )

    assert review_id > 0

    reviews = get_media_reviews(media_id)

    assert len(reviews) == 1
    assert reviews[0][0] == "Alice"
    assert reviews[0][1] == 5
    assert reviews[0][2] == "Excellent movie!"


def test_add_review_without_comment(review_setup):
    alice_id, _, media_id = review_setup

    review_id = add_review(alice_id, media_id, 4)

    assert review_id > 0
    assert len(get_media_reviews(media_id)) == 1


def test_duplicate_review_rejected(review_setup):
    alice_id, _, media_id = review_setup

    add_review(alice_id, media_id, 5, "First review")

    with pytest.raises(sqlite3.IntegrityError):
        add_review(alice_id, media_id, 4, "Second review")


@pytest.mark.parametrize("rating", [0, 6, -1])
def test_invalid_rating_rejected(review_setup, rating):
    alice_id, _, media_id = review_setup

    with pytest.raises(sqlite3.IntegrityError):
        add_review(alice_id, media_id, rating)


def test_nonexistent_user_rejected(review_setup):
    _, _, media_id = review_setup

    with pytest.raises(sqlite3.IntegrityError):
        add_review(99999, media_id, 5)


def test_nonexistent_media_rejected(review_setup):
    alice_id, _, _ = review_setup

    with pytest.raises(sqlite3.IntegrityError):
        add_review(alice_id, 99999, 5)


def test_update_review(review_setup):
    alice_id, _, media_id = review_setup

    add_review(alice_id, media_id, 3, "It was okay.")

    result = update_review(
        alice_id,
        media_id,
        5,
        "Actually, it was excellent."
    )

    assert result == 1

    reviews = get_media_reviews(media_id)

    assert reviews[0][1] == 5
    assert reviews[0][2] == "Actually, it was excellent."


def test_update_nonexistent_review(review_setup):
    alice_id, _, media_id = review_setup

    result = update_review(
        alice_id,
        media_id,
        4,
        "Updated review"
    )

    assert result == 0


def test_get_top_rated_media(review_setup):
    alice_id, bob_id, media_id = review_setup

    add_review(alice_id, media_id, 5, "Excellent")
    add_review(bob_id, media_id, 3, "Good")

    results = get_top_rated_media()

    assert len(results) == 1
    assert results[0][0] == "Interstellar"
    assert results[0][1] == 4.0



def test_add_favourite(review_setup):
    alice_id, _, media_id = review_setup

    add_favourite(alice_id, media_id)

    favourites = get_favourites(alice_id)

    assert len(favourites) == 1
    assert favourites[0][0] == media_id
    assert favourites[0][1] == "Interstellar"


def test_remove_favourite(review_setup):
    alice_id, _, media_id = review_setup

    add_favourite(alice_id, media_id)

    result = remove_favourite(alice_id, media_id)

    assert result == 1
    assert get_favourites(alice_id) == []


def test_notification_for_favourite_media(review_setup, capsys):
    alice_id, bob_id, media_id = review_setup

    add_favourite(alice_id, media_id)
    add_review(bob_id, media_id, 5, "Excellent movie")

    check_notifications(media_id)

    output = capsys.readouterr().out

    assert f"Notification for user {alice_id}" in output
    assert "Bob reviewed your favourite media 'Interstellar'." in output


def test_concurrent_review_submissions(review_setup):
    alice_id, bob_id, media_id = review_setup

    # Create three more users.
    charlie_id = add_user("Charlie", "charlie@example.com")
    david_id = add_user("David", "david@example.com")
    emma_id = add_user("Emma", "emma@example.com")

    user_ids = [
        alice_id,
        bob_id,
        charlie_id,
        david_id,
        emma_id
    ]

    # Submit reviews concurrently.
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = []

        for user_id in user_ids:
            future = executor.submit(
                add_review,
                user_id,
                media_id,
                5,
                "Excellent movie"
            )

            futures.append(future)

        review_ids = []

        for future in futures:
            review_ids.append(future.result())

    # All five reviews should be stored.
    assert len(review_ids) == 5
    assert len(get_media_reviews(media_id)) == 5
