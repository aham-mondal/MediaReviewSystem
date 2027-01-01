import pytest
import sqlite3

from mediareviewsystem.operations import add_user, get_user, list_users

def test_add_user(test_db):
    user_id = add_user("Alice", "alice@example.com")

    assert isinstance(user_id, int)
    assert user_id > 0


def test_get_user(test_db):
    user_id = add_user("Alice", "alice@example.com")

    user = get_user(user_id)

    assert user is not None
    assert user[0] == user_id
    assert user[1] == "Alice"
    assert user[2] == "alice@example.com"


def test_get_nonexistent_user(test_db):
    user = get_user(999)

    assert user is None


def test_duplicate_username_rejected(test_db):
    add_user("Alice", "alice@example.com")

    with pytest.raises(sqlite3.IntegrityError):
        add_user("Alice", "another@example.com")


def test_duplicate_email_rejected(test_db):
    add_user("Alice", "alice@example.com")

    with pytest.raises(sqlite3.IntegrityError):
        add_user("Bob", "alice@example.com")


def test_empty_username_rejected(test_db):
    with pytest.raises(ValueError):
        add_user("   ", "alice@example.com")


def test_invalid_email_rejected(test_db):
    with pytest.raises(ValueError):
        add_user("Alice", "not-an-email")


def test_list_users(test_db):
    add_user("Alice", "alice@example.com")

    assert list_users() == [(1, "Alice", 0)]
