import pytest

from mediareviewsystem.operations import (
    add_media,
    get_media,
    list_media,
    search_media
)

def test_add_movie(test_db):
    media_id = add_media(
        "movie",
        {
            "title": "Interstellar",
            "genre": "Sci-Fi",
            "release_year": 2014,
            "description": "A journey through space.",
            "director": "Christopher Nolan",
            "runtime_minutes": 169
        }
    )

    assert media_id > 0

    result = get_media(media_id)

    assert result is not None
    assert result[0][1] == "Interstellar"
    assert result[0][2] == "movie"
    assert result[1][1] == "Christopher Nolan"


def test_add_web_show(test_db):
    media_id = add_media(
        "web_show",
        {
            "title": "Breaking Bad",
            "genre": "Crime",
            "release_year": 2008,
            "description": "A chemistry teacher enters the drug trade.",
            "creator": "Vince Gilligan",
            "seasons": 5,
            "episodes": 62
        }
    )

    result = get_media(media_id)

    assert result is not None
    assert result[0][1] == "Breaking Bad"
    assert result[0][2] == "web_show"
    assert result[1][1] == "Vince Gilligan"


def test_add_song(test_db):
    media_id = add_media(
        "song",
        {
            "title": "Blinding Lights",
            "genre": "Synth-pop",
            "release_year": 2019,
            "description": "A synth-pop song.",
            "artist": "The Weeknd",
            "duration_seconds": 200,
            "album": "After Hours"
        }
    )

    result = get_media(media_id)

    assert result is not None
    assert result[0][1] == "Blinding Lights"
    assert result[0][2] == "song"
    assert result[1][1] == "The Weeknd"


def test_list_media(test_db):
    add_media(
        "movie",
        {
            "title": "Interstellar",
            "genre": "Sci-Fi",
            "release_year": 2014,
            "description": "A space adventure.",
            "director": "Christopher Nolan",
            "runtime_minutes": 169
        }
    )

    add_media(
        "song",
        {
            "title": "Blinding Lights",
            "genre": "Synth-pop",
            "release_year": 2019,
            "description": "A synth-pop song.",
            "artist": "The Weeknd",
            "duration_seconds": 200
        }
    )

    results = list_media()

    assert len(results) == 2


def test_search_media(test_db):
    add_media(
        "movie",
        {
            "title": "Interstellar",
            "genre": "Sci-Fi",
            "release_year": 2014,
            "description": "A space adventure.",
            "director": "Christopher Nolan",
            "runtime_minutes": 169
        }
    )

    results = search_media("Inter")

    assert len(results) == 1
    assert results[0][1] == "Interstellar"


def test_get_nonexistent_media(test_db):
    result = get_media(999)

    assert result is None


def test_invalid_media_type(test_db):
    with pytest.raises(ValueError):
        add_media(
            "podcast",
            {
                "title": "Example",
                "genre": "Talk",
                "release_year": 2020,
                "description": "Example description"
            }
        )


MOVIE = {
    "title": "Inception",
    "genre": "Sci-Fi",
    "release_year": "2010",
    "description": "",
    "director": "Christopher Nolan",
    "runtime_minutes": "148"
}


def test_text_numbers_are_converted(test_db):
    media_id = add_media("movie", MOVIE)

    media, details = get_media(media_id)

    assert media[4] == 2010
    assert details[2] == 148


@pytest.mark.parametrize("field, value", [
    ("title", "  "),
    ("release_year", "abc"),
    ("runtime_minutes", "-5"),
    ("runtime_minutes", "0")
])
def test_invalid_media_value_rejected(test_db, field, value):
    with pytest.raises(ValueError):
        add_media("movie", {**MOVIE, field: value})

    assert list_media() == []


def test_duplicate_media_rejected(test_db):
    add_media("movie", MOVIE)

    with pytest.raises(ValueError):
        add_media("movie", {**MOVIE, "title": "inception"})

    assert len(list_media()) == 1
