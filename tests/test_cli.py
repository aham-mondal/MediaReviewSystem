"""Tests that run commands the same way a user types them."""

import sys

import pytest

import media_review
from mediareviewsystem import operations


def run(monkeypatch, *arguments):
    monkeypatch.setattr(sys, "argv", ["media_review.py", *arguments])
    media_review.main()


@pytest.fixture
def setup(test_db):
    user_id = operations.add_user("Alice", "alice@example.com")
    media_id = operations.add_media("movie", {
        "title": "Interstellar",
        "genre": "Sci-Fi",
        "release_year": 2014,
        "description": "",
        "director": "Christopher Nolan",
        "runtime_minutes": 169
    })
    return user_id, media_id


def test_review_asks_for_user_id(setup, monkeypatch, capsys):
    user_id, media_id = setup
    monkeypatch.setattr("builtins.input", lambda prompt: str(user_id))

    run(monkeypatch, "--review", str(media_id), "5", "Great")

    assert "Review submitted successfully!" in capsys.readouterr().out
    assert operations.get_media_reviews(media_id) == [("Alice", 5, "Great")]


@pytest.mark.parametrize("arguments, message", [
    (["--register", "Alice", "new@example.com"], "username is already taken"),
    (["--review", "1", "9", "x", "--user-id", "1"], "between 1 and 5"),
    (["--review", "abc", "5", "x", "--user-id", "1"], "whole number"),
    (["--review", "99", "5", "x", "--user-id", "1"], "does not exist"),
    (["--recommend", "99"], "User 99 does not exist"),
    (["--bulk-review", "missing.csv", "--user-id", "1"], "missing.csv")
])
def test_mistakes_show_a_message(setup, monkeypatch, capsys,
                                 arguments, message):
    with pytest.raises(SystemExit):
        run(monkeypatch, *arguments)

    assert message in capsys.readouterr().out


def test_add_media_command(test_db, monkeypatch):
    answers = iter(["Song", "Pop", "2020", "", "Singer", "", "180"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))

    run(monkeypatch, "--add-media", "song")

    assert operations.list_media()[0][1] == "Song"
