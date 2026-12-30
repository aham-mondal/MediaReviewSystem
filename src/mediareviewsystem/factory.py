from mediareviewsystem.models import Movie, WebShow, Song

def create_media(media_type, details):
    """
    Create the appropriate media object based on its type.

    media_type: movie, web_show, or song
    details: dictionary containing media information
    """

    if media_type == "movie":
        return Movie(**details)

    elif media_type == "web_show":
        return WebShow(**details)

    elif media_type == "song":
        return Song(**details)

    else:
        raise ValueError("Invalid media type. Choose movie, web_show, or song.")
