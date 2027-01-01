from mediareviewsystem.models import Movie, WebShow, Song

# Fields that must be positive whole numbers.
NUMBER_FIELDS = [
    "release_year",
    "runtime_minutes",
    "seasons",
    "episodes",
    "duration_seconds"
]

# Fields that may be left empty.
OPTIONAL_FIELDS = ["description", "album"]


def clean_details(details):
    """Check the values and convert number fields from text to int."""
    cleaned = {}

    for name, value in details.items():
        text = str(value or "").strip()

        if name in NUMBER_FIELDS:
            if not text.isdecimal() or int(text) == 0:
                raise ValueError(f"{name} must be a positive whole number.")
            cleaned[name] = int(text)

        else:
            if not text and name not in OPTIONAL_FIELDS:
                raise ValueError(f"{name} cannot be empty.")
            cleaned[name] = text

    return cleaned


def create_media(media_type, details):
    """
    Create the appropriate media object based on its type.

    media_type: movie, web_show, or song
    details: dictionary containing media information
    """

    if media_type == "movie":
        return Movie(**clean_details(details))

    elif media_type == "web_show":
        return WebShow(**clean_details(details))

    elif media_type == "song":
        return Song(**clean_details(details))

    else:
        raise ValueError("Invalid media type. Choose movie, web_show, or song.")
