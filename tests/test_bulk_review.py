import pytest

import media_review
from mediareviewsystem import operations


@pytest.fixture
def user_and_media(test_db):
    user_id = operations.add_user("Alice", "alice@example.com")

    media_ids = []
    for title in ["First", "Second"]:
        media_ids.append(operations.add_media("movie", {
            "title": title,
            "genre": "Drama",
            "release_year": 2020,
            "description": "",
            "director": "Someone",
            "runtime_minutes": 100
        }))

    return user_id, media_ids


def write_csv(tmp_path, text, encoding="utf-8"):
    file_path = tmp_path / "reviews.csv"
    file_path.write_text(text, encoding=encoding)
    return str(file_path)


def test_bulk_review_adds_all_rows(user_and_media, tmp_path, capsys):
    user_id, (first, second) = user_and_media
    file_name = write_csv(
        tmp_path,
        f"media_id, rating, comment\n{first}, 5, Great\n{second}, 4, Good\n"
    )

    media_review.bulk_review(file_name, user_id)

    assert "Finished: 2 added, 0 not added." in capsys.readouterr().out
    assert operations.get_media_reviews(first) == [("Alice", 5, "Great")]


def test_bad_rows_do_not_stop_good_rows(user_and_media, tmp_path, capsys):
    user_id, (first, second) = user_and_media
    file_name = write_csv(
        tmp_path,
        f"media_id,rating,comment\n{first}\n999,5,Missing\n{second},4,Good\n"
    )

    media_review.bulk_review(file_name, user_id)

    output = capsys.readouterr().out
    assert "Finished: 1 added, 2 not added." in output
    assert "Line 2: rating must be a whole number." in output


def test_repeated_media_keeps_the_first_row(user_and_media, tmp_path, capsys):
    user_id, (first, _) = user_and_media
    file_name = write_csv(
        tmp_path,
        f"media_id,rating,comment\n{first},5,First row\n{first},1,Second row\n"
    )

    media_review.bulk_review(file_name, user_id)

    assert "Line 3: skipped" in capsys.readouterr().out
    assert operations.get_media_reviews(first) == [("Alice", 5, "First row")]


def test_file_saved_by_excel(user_and_media, tmp_path):
    user_id, (first, _) = user_and_media
    file_name = write_csv(
        tmp_path, f"media_id,rating,comment\n{first},5,Great\n",
        encoding="utf-8-sig"
    )

    media_review.bulk_review(file_name, user_id)

    assert len(operations.get_media_reviews(first)) == 1


def test_wrong_header_rejected(user_and_media, tmp_path):
    user_id, _ = user_and_media
    file_name = write_csv(tmp_path, "id,score\n1,5\n")

    with pytest.raises(ValueError):
        media_review.bulk_review(file_name, user_id)
