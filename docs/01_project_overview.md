# Project Overview

## What is this project?

A command-line (CLI) application where users review **movies, web shows and
songs**, and get **recommendations** and **alerts**.

**One-line answer:** "It is a Python CLI app that stores reviews in SQLite,
caches them in Redis, imports many reviews using threads, and uses the Factory
and Observer design patterns."

## What it must do, and where that happens

| Requirement | Command | Main code |
|---|---|---|
| Add users | `--register` | `operations.add_user` |
| Track users | `--users` | `operations.list_users` |
| Add media | `--add-media` | `factory.create_media`, `operations.add_media` |
| View all media | `--list` | `operations.list_media` |
| Search by title | `--search` | `operations.search_media` |
| Add a review | `--review` | `operations.add_review` |
| Add many reviews | `--bulk-review` | `media_review.bulk_review` |
| Top-rated | `--top-rated` | `operations.get_top_rated_media` |
| Recommendations | `--recommend` | `operations.get_recommendations` |
| Notifications | `--notification` | `notifications.py` |

Extra commands: `--reviews`, `--update-review`, `--favourite`, `--unfavourite`,
`--favourites`.

## Technologies and why

| Technology | Used for | Why |
|---|---|---|
| Python | All the code | Readable, with many tools built in |
| SQLite | Permanent storage | A database in one file, no server needed |
| Redis | Caching reviews | Very fast, because it keeps data in memory |
| Threads | Bulk review | Handle several CSV rows at the same time |
| Factory Pattern | Creating media | One place decides which class to create |
| Observer Pattern | Notifications | Tell many users about one event |
| pytest | Testing | Check automatically that things still work |
| Git | Version control | Keep the history of every change |

## Files

```text
media_review.py          the commands the user types
seed_media.py            loads six sample media items
reviews.csv              example file for bulk review
src/mediareviewsystem/
    database.py          connects to SQLite and creates tables
    models.py            the Movie, WebShow and Song classes
    factory.py           checks input and creates the right class
    operations.py        all the SQL for users, media, reviews, favourites
    notifications.py     Observer Pattern and alerts
    cache.py             Redis
tests/                   automated tests
docs/                    these documents
data/media_reviews.db    the database (created automatically, not in Git)
```

## Suggested reading order

1. This file.
2. [04 Architecture](04_application_architecture_and_design.md)
3. [02 Database](02_database_and_user_management.md),
   [03 Media and Factory](03_media_catalog_and_factory.md),
   [05 Reviews](05_review_management.md)
4. [08 Bulk CSV](08_bulk_csv_processing.md),
   [10 Transactions and threads](10_transactions_and_concurrent_operations.md),
   [09 Redis](09_redis_caching.md),
   [07 Notifications](07_notification_system.md),
   [06 Recommendations](06_favourites_and_recommendation_engine.md)
5. [13 Code walkthrough](13_code_walkthrough.md), with the code open beside it
6. [11 Testing](11_testing_strategy.md), [12 Decisions and Git](12_project_decisions.md)
7. [14 Whiteboard and demo](14_whiteboard_and_demo.md) the day before

## Not built (on purpose)

Authentication and login, a web page, and other bonus features. `--user-id` is
trusted as typed, so this is not secure for real users.
