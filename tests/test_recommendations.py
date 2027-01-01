import pytest

from mediareviewsystem import operations


def add_movie(title, genre):
    return operations.add_media("movie", {
        "title": title,
        "genre": genre,
        "release_year": 2020,
        "description": "",
        "director": "Someone",
        "runtime_minutes": 100
    })


@pytest.fixture
def setup(test_db):
    user_id = operations.add_user("Alice", "alice@example.com")
    liked = add_movie("Liked", "Sci-Fi")
    same_genre = add_movie("Same genre", "Sci-Fi")
    other_genre = add_movie("Other genre", "Crime")
    return user_id, liked, same_genre, other_genre


@pytest.mark.parametrize("rating", [4, 5])
def test_recommends_unreviewed_media_from_liked_genre(setup, rating):
    user_id, liked, same_genre, _ = setup
    operations.add_review(user_id, liked, rating)

    results = operations.get_recommendations(user_id)

    assert [row[0] for row in results] == [same_genre]


def test_low_rating_gives_no_recommendations(setup):
    user_id, liked, _, _ = setup
    operations.add_review(user_id, liked, 3)

    assert operations.get_recommendations(user_id) == []


def test_user_without_reviews_gets_nothing(setup):
    user_id = setup[0]

    assert operations.get_recommendations(user_id) == []
