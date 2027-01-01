# Media Review and Recommendation System

A Python command-line application for reviewing movies, web shows and songs,
with recommendations and notifications.

## Features

- Add and list users
- Add, list and search media (Factory Pattern)
- Add and update reviews, rated 1 to 5
- Bulk review from a CSV file, using threads
- Redis caching of reviews, with SQLite as a fallback
- Top-rated media and genre-based recommendations
- Favourites, with alerts for new reviews (Observer Pattern)

## Setup

Needs Python 3.15+, [uv](https://docs.astral.sh/uv/) and Docker.

    uv sync
    .venv\Scripts\activate
    docker run -d --name media-review-redis --restart unless-stopped -p 6379:6379 redis:7-alpine
    python seed_media.py

If the Redis container already exists: `docker start media-review-redis`.

## Commands

| Task | Command |
|---|---|
| View all media | `python media_review.py --list` |
| Search by title | `python media_review.py --search <title>` |
| Add a review | `python media_review.py --review <media_id> <rating> <comment>` |
| Add multiple reviews | `python media_review.py --bulk-review <file_name>` |
| Top-rated | `python media_review.py --top-rated` |
| Recommendations | `python media_review.py --recommend <user_id>` |
| Notifications | `python media_review.py --notification <media_id>` |
| Register a user | `python media_review.py --register <username> <email>` |
| List users | `python media_review.py --users` |
| Add media | `python media_review.py --add-media movie` (or `web_show`, `song`) |
| Show reviews | `python media_review.py --reviews <media_id>` |
| Update a review | `python media_review.py --update-review <media_id> <rating> <comment>` |
| Add a favourite | `python media_review.py --favourite <media_id>` |
| Remove a favourite | `python media_review.py --unfavourite <media_id>` |
| Show favourites | `python media_review.py --favourites <user_id>` |

Commands that act for a user ask for your user ID, or take `--user-id <id>`.

The CSV file for `--bulk-review` looks like this:

    media_id,rating,comment
    1,5,Excellent movie

## Tests

    uv run pytest

## Documentation

Start with [docs/01_project_overview.md](docs/01_project_overview.md). For a
line-by-line explanation see
[docs/13_code_walkthrough.md](docs/13_code_walkthrough.md), and for a demo
script see [docs/14_whiteboard_and_demo.md](docs/14_whiteboard_and_demo.md).

## Not included

Login and sessions. The user ID is trusted as typed.
