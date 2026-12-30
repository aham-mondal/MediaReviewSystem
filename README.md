# Media Review and Recommendation System

A Python-based command-line application for managing a media catalog,
registering users, submitting reviews, discovering highly rated content,
and receiving genre-based recommendations.

## Features

- User registration and lookup
- Media catalog management
- Support for movies, web shows, and songs
- Media search and listing
- Review submission and updates
- Review ratings from 1 to 5
- Top-rated media listing
- Favourites management
- Genre-based recommendations
- Observer Pattern-based notifications
- Bulk review submission using CSV files
- Concurrent processing of bulk review submissions
- Redis caching for media reviews
- SQLite fallback when Redis is unavailable
- Automated testing using pytest

## Technology Stack

- Python 3.15+
- SQLite
- Redis
- Docker (for running Redis)
- uv (dependency and project management)
- argparse (command-line interface)
- pytest (automated testing)

## Project Structure

    MediaReviewSystem/
    |-- docs/
    |-- src/
    |   `-- mediareviewsystem/
    |       |-- __init__.py
    |       |-- cache.py
    |       |-- database.py
    |       |-- factory.py
    |       |-- models.py
    |       |-- notifications.py
    |       `-- operations.py
    |-- tests/
    |   |-- conftest.py
    |   |-- test_media.py
    |   |-- test_reviews.py
    |   `-- test_users.py
    |-- media_review.py
    |-- reviews.csv
    |-- pyproject.toml
    |-- uv.lock
    `-- README.md

Note: The SQLite database is created locally in the data/ directory.
It is intentionally excluded from Git.

## Setup

Install dependencies:

    uv sync

Start Redis using Docker:

    docker run -d --name media-review-redis --restart unless-stopped -p 6379:6379 redis:7-alpine

If the container already exists:

    docker start media-review-redis

## Running the Application

Display available commands:

    uv run python media_review.py --help

List media:

    uv run python media_review.py --list

Search for media:

    uv run python media_review.py --search "Interstellar"

Register a user:

    uv run python media_review.py --register username email@example.com

Submit a review:

    uv run python media_review.py --review 1 5 "Excellent movie" --user-id 1

Update a review:

    uv run python media_review.py --update-review 1 4 "Updated review" --user-id 1

Submit bulk reviews:

    uv run python media_review.py --bulk-review reviews.csv --user-id 1

Display top-rated media:

    uv run python media_review.py --top-rated

Get recommendations:

    uv run python media_review.py --recommend 1

Display reviews for media:

    uv run python media_review.py --reviews 1

Add a favourite:

    uv run python media_review.py --favourite 1 --user-id 1

List favourites:

    uv run python media_review.py --favourites 1

Check notifications:

    uv run python media_review.py --notification 1

## Running Tests

Run the complete test suite:

    uv run pytest -v

## Redis Caching

The application uses Redis to cache media reviews.

Cached reviews have a time-to-live of 300 seconds. Review changes invalidate the corresponding cache entry.

If Redis is unavailable, the application falls back to retrieving reviews directly from SQLite.

## Design Patterns

- Factory Pattern: Creates the appropriate media model based on media type.
- Observer Pattern: Notifies users when another user reviews media they have favourited.

## Development Status

The core command-line application has been implemented, including database
operations, media management, reviews, favourites, recommendations,
notifications, bulk CSV processing, Redis caching, and automated tests.

The project is supported by detailed documentation covering implementation
decisions, database design, architecture, concurrency, caching, and testing.
