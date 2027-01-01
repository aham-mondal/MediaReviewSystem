import sqlite3

import pytest

from mediareviewsystem import operations
from mediareviewsystem.notifications import (
    check_notifications,
    show_user_notifications
)


@pytest.fixture
def setup(test_db):
    alice = operations.add_user("Alice", "alice@example.com")
    bob = operations.add_user("Bob", "bob@example.com")
    media_id = operations.add_media("movie", {
        "title": "Interstellar",
        "genre": "Sci-Fi",
        "release_year": 2014,
        "description": "",
        "director": "Christopher Nolan",
        "runtime_minutes": 169
    })
    return alice, bob, media_id


def test_new_review_alerts_the_favourite_owner_once(setup, capsys):
    alice, bob, media_id = setup
    operations.add_favourite(alice, media_id)
    operations.add_review(bob, media_id, 5)

    show_user_notifications(alice)
    assert "Bob reviewed your favourite media" in capsys.readouterr().out

    # It has been read, so it is not shown again.
    show_user_notifications(alice)
    assert capsys.readouterr().out == ""


def test_no_alert_for_your_own_review(setup, capsys):
    alice, _, media_id = setup
    operations.add_favourite(alice, media_id)
    operations.add_review(alice, media_id, 5)

    check_notifications(media_id)

    assert "No new notifications." in capsys.readouterr().out


def test_no_alert_for_reviews_written_before_favouriting(setup, capsys):
    alice, bob, media_id = setup
    operations.add_review(bob, media_id, 5)
    operations.add_favourite(alice, media_id)

    check_notifications(media_id)

    assert "No new notifications." in capsys.readouterr().out


def test_every_favourite_owner_is_alerted(setup, capsys):
    alice, bob, media_id = setup
    carol = operations.add_user("Carol", "carol@example.com")
    operations.add_favourite(alice, media_id)
    operations.add_favourite(bob, media_id)
    operations.add_review(carol, media_id, 4)

    check_notifications(media_id)

    output = capsys.readouterr().out
    assert f"Notification for user {alice}" in output
    assert f"Notification for user {bob}" in output


def test_rejected_review_creates_no_alert(setup, capsys):
    alice, bob, media_id = setup
    operations.add_favourite(alice, media_id)

    with pytest.raises(sqlite3.IntegrityError):
        operations.add_review(bob, media_id, 9)

    check_notifications(media_id)

    assert "No new notifications." in capsys.readouterr().out
