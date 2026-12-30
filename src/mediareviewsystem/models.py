from dataclasses import dataclass
# --------------------------------------------------
# Media models
# --------------------------------------------------
@dataclass
class Media:
    """Base model containing attributes common to all media."""

    title: str
    genre: str
    release_year: int
    description: str


@dataclass
class Movie(Media):
    """Represents a movie."""

    director: str
    runtime_minutes: int


@dataclass
class WebShow(Media):
    """Represents a web show."""

    creator: str
    seasons: int
    episodes: int


@dataclass
class Song(Media):
    """Represents a song."""

    artist: str
    duration_seconds: int
    album: str | None = None


# --------------------------------------------------
# Review model
# --------------------------------------------------
@dataclass
class Review:
    """Represents a user's review of a media item."""

    user_id: int
    media_id: int
    rating: int
    review_text: str = ""
