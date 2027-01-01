"""Add sample media so the application can be tried straight away.

Run once:  python seed_media.py
"""

from mediareviewsystem.database import initialize_database
from mediareviewsystem.operations import add_media

# The order matters: reviews.csv expects these to get media IDs 1 to 6.
SAMPLE_MEDIA = [
    ("movie", {
        "title": "Interstellar", "genre": "Sci-Fi", "release_year": 2014,
        "description": "A journey through space and time.",
        "director": "Christopher Nolan", "runtime_minutes": 169
    }),
    ("web_show", {
        "title": "Breaking Bad", "genre": "Crime", "release_year": 2008,
        "description": "A chemistry teacher enters the drug trade.",
        "creator": "Vince Gilligan", "seasons": 5, "episodes": 62
    }),
    ("song", {
        "title": "Blinding Lights", "genre": "Pop", "release_year": 2019,
        "description": "A synth-pop song.",
        "artist": "The Weeknd", "album": "After Hours", "duration_seconds": 200
    }),
    ("movie", {
        "title": "Inception", "genre": "Sci-Fi", "release_year": 2010,
        "description": "A thief enters people's dreams.",
        "director": "Christopher Nolan", "runtime_minutes": 148
    }),
    ("web_show", {
        "title": "Stranger Things", "genre": "Sci-Fi", "release_year": 2016,
        "description": "Strange events in a small town.",
        "creator": "The Duffer Brothers", "seasons": 5, "episodes": 42
    }),
    ("song", {
        "title": "Shape of You", "genre": "Pop", "release_year": 2017,
        "description": "A pop song.",
        "artist": "Ed Sheeran", "album": "Divide", "duration_seconds": 234
    })
]


def seed_media():
    initialize_database()

    for media_type, details in SAMPLE_MEDIA:
        try:
            media_id = add_media(media_type, details)
            print(f"Added {details['title']} (media ID {media_id})")

        except ValueError as error:
            print(f"Skipped: {error}")


if __name__ == "__main__":
    seed_media()
