import pytest

from mediareviewsystem import database, operations


@pytest.fixture
def test_db(tmp_path, monkeypatch):
    test_db_path = tmp_path / "test_media_reviews.db"

    # Use a separate SQLite database for testing.
    monkeypatch.setattr(database, "DB_PATH", test_db_path)

    # Disable Redis access during automated tests.
    monkeypatch.setattr(
        operations, "get_cached_reviews",
        lambda media_id: None
    )

    monkeypatch.setattr(
        operations, "cache_reviews",
        lambda media_id, reviews: None
    )

    monkeypatch.setattr(
        operations, "clear_cached_reviews",
        lambda media_id: None
    )

    database.initialize_database()

    return test_db_path