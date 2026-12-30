

# Media Review and Recommendation System

## 1. Project Overview

The Media Review and Recommendation System is a Python-based command-line application that allows users to browse media, submit reviews, manage favourites, and receive simple media recommendations.

The application supports three media categories:

- Movies
- Web shows
- Songs

It uses SQLite for persistent relational data storage and Redis to cache frequently requested media reviews. It also demonstrates two object-oriented design patterns: Factory Pattern for creating media objects and Observer Pattern for notifications.

The project is designed as a learning-oriented backend application. Its implementation focuses on readable Python code, relational database concepts, transaction handling, caching, concurrency, testing, and modular programming.

## 2. Project Objectives

The main objectives are:

1. Build a functional command-line application using Python.
2. Design a relational database using SQLite.
3. Support different media types with shared and type-specific information.
4. Allow users to register and manage reviews.
5. Prevent users from submitting duplicate reviews for the same media.
6. Support bulk review submission through CSV files.
7. Handle multiple review submissions using Python threads.
8. Cache frequently accessed reviews using Redis.
9. Implement Factory Pattern for media object creation.
10. Implement Observer Pattern for notifications.
11. Provide basic genre-based recommendations.
12. Write automated tests using pytest.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application implementation |
| SQLite | Persistent relational database |
| Redis | Caching frequently accessed reviews |
| Docker | Running Redis locally in a container |
| pytest | Automated testing |
| argparse | Command-line argument handling |
| csv | Reading bulk review files |
| ThreadPoolExecutor | Processing bulk reviews concurrently |
| Git | Version control |
| uv | Python project and dependency management |

## 4. Project Architecture

The application uses a small modular architecture. It does not implement separate service and repository layers.

### 4.1 Architecture diagram

```text
                    User
                     |
                     v
              media_review.py
              (CLI Interface)
                     |
          +----------+-----------+
          |                      |
          v                      v
      operations.py          notifications.py
          |                      |
          |                      |
    +-----+------+               |
    |            |               |
    v            v               v
 factory.py   cache.py      Observer Pattern
    |            |
    v            v
 models.py      Redis
    |
    v
 database.py
    |
    v
  SQLite
```

The diagram represents the main responsibilities and dependencies. `operations.py` coordinates most application operations and interacts directly with SQLite and Redis through the relevant modules.

### 4.2 CLI module — `media_review.py`

This is the application's entry point.

Responsibilities:

- Read command-line arguments.
- Identify the requested operation.
- Call the appropriate function from the application modules.
- Display results and error messages.
- Process bulk review CSV files.

The CLI handles user interaction, while the actual database operations are implemented in `operations.py`.

### 4.3 Database module — `database.py`

Responsibilities:

- Define the SQLite database location.
- Establish database connections.
- Enable SQLite foreign-key enforcement.
- Create the required tables.
- Initialize the database.

The `get_connection()` function returns a normal SQLite connection. Functions using it are responsible for committing or rolling back transactions and closing their connections.

### 4.4 Models module — `models.py`

Contains Python dataclasses representing the application's main objects.

The project uses:

- `Media` — common media attributes.
- `Movie` — movie-specific attributes.
- `WebShow` — web-show-specific attributes.
- `Song` — song-specific attributes.
- `Review` — review information.

Inheritance allows the three media types to reuse common attributes from `Media`.

### 4.5 Factory module — `factory.py`

Contains the `create_media()` function.

It accepts a media type and a dictionary of details, then creates the appropriate object:

- `Movie`
- `WebShow`
- `Song`

This implements the Factory Pattern and keeps media object creation in one place.

### 4.6 Operations module — `operations.py`

This module contains the application's main data operations.

Responsibilities include:

- Registering users.
- Retrieving users.
- Adding and retrieving media.
- Listing and searching media.
- Adding and updating reviews.
- Retrieving media reviews.
- Calculating top-rated media.
- Adding and removing favourites.
- Retrieving favourites.
- Generating recommendations.

It directly executes parameterized SQL queries using SQLite connections.

### 4.7 Cache module — `cache.py`

Uses Redis to cache media reviews.

Responsibilities:

- Connect to Redis.
- Retrieve cached reviews.
- Store reviews in Redis.
- Delete cached reviews when review data changes.

The cache uses a cache-aside approach. If Redis is unavailable, the application continues retrieving reviews from SQLite.

### 4.8 Notification module — `notifications.py`

Implements the Observer Pattern.

The module contains:

- `User` — an observer that receives notification messages.
- `NotificationManager` — maintains observers and notifies them.
- `check_notifications()` — identifies users who favourited media that another user has reviewed.

Notifications are currently printed to the console. They are not stored in a persistent notification table.

## 5. Database Design

The application uses SQLite as its primary database.

The database contains seven tables:

| Table | Responsibility |
|---|---|
| `users` | Stores registered users |
| `media` | Stores common information about all media |
| `movies` | Stores movie-specific information |
| `web_shows` | Stores web-show-specific information |
| `songs` | Stores song-specific information |
| `reviews` | Stores user reviews and ratings |
| `favourites` | Stores users' favourite media |

### 5.1 Media table design

The `media` table stores common information such as:

- Media ID
- Title
- Media type
- Genre
- Release year
- Description

The three subtype tables store their additional attributes.

For example:

- `movies` stores director and runtime.
- `web_shows` stores creator, seasons, and episodes.
- `songs` stores artist, duration, and album.

Each subtype table uses the media ID as its primary key and references the parent `media` table.

### 5.2 Review relationships

A review connects a user to a media item.

The `reviews` table stores:

- Review ID
- User ID
- Media ID
- Rating
- Review text
- Review timestamp

A unique constraint on `(user_id, media_id)` prevents a user from creating multiple reviews for the same media item.

The user can update their existing review instead.

### 5.3 Favourite relationships

The `favourites` table connects users and media items.

A unique constraint on `(user_id, media_id)` prevents duplicate favourite entries.

## 6. Core Features

### 6.1 User management

Users can register with a username and email address.

The database enforces uniqueness for both fields.

### 6.2 Media management

The application supports adding and retrieving movies, web shows, and songs.

Media creation uses the Factory Pattern to construct the correct Python object.

### 6.3 Review management

Users can:

- Submit reviews.
- Update existing reviews.
- View reviews for a media item.
- View top-rated media.

Ratings are restricted to the application's accepted range of 1–5.

### 6.4 Bulk review submission

Users can submit multiple reviews through a CSV file.

The application reads the CSV rows and processes review submissions using `ThreadPoolExecutor`.

Each review operation obtains its own SQLite connection and transaction.

SQLite allows concurrent readers but serializes writes, so multiple worker threads do not mean that SQLite performs multiple simultaneous writes.

### 6.5 Redis caching

Media reviews are cached using Redis.

The cache key follows this format:

```text
reviews:<media_id>
```

Cached entries have a time-to-live of 300 seconds.

When a review is added or successfully updated, the corresponding cache entry is invalidated.

If Redis is unavailable, review retrieval falls back to SQLite.

### 6.6 Notifications

When a user checks notifications for a media item, the application identifies other users who reviewed media that the user has favourited.

The Observer Pattern sends the notification messages to the relevant observers.

The current implementation does not maintain notification history or read/unread status.

### 6.7 Recommendations

The recommendation system uses a simple genre-based approach.

It:

1. Finds genres of media that the user rated at least 4.
2. Finds other media belonging to those genres.
3. Excludes media the user has already reviewed.

It does not currently use collaborative filtering, machine learning, or favourites as recommendation signals.

## 7. Important Architectural Decisions

### 7.1 SQLite instead of a server database

SQLite was selected because the project is a small local application and does not require a separately managed database server.

It provides relational tables, SQL queries, transactions, constraints, and foreign-key relationships.

### 7.2 Separate media subtype tables

A shared `media` table stores common attributes, while separate tables store fields specific to movies, web shows, and songs.

This avoids placing unrelated nullable fields in one large table.

### 7.3 Direct operations module

The project keeps database operations in a single `operations.py` module instead of introducing separate service and repository layers.

This keeps the application easier to understand and maintain at its current size.

The trade-off is that the module may become large as more features are introduced.

### 7.4 Redis cache-aside strategy

SQLite remains the source of truth. Redis stores temporary copies of frequently accessed review data.

Cache invalidation after successful review changes prevents the application from continuing to serve outdated cached reviews.

### 7.5 Observer Pattern for notifications

The Observer Pattern separates notification delivery from the logic that identifies relevant users.

The current implementation is intentionally simple and uses in-memory observers.

## 8. Security and Reliability Considerations

The project incorporates several basic safeguards:

- Parameterized SQL queries are used to reduce SQL injection risks.
- SQLite constraints protect data integrity.
- Foreign keys maintain relationships between records.
- Transactions allow operations to commit or roll back.
- Database connections are closed after use.
- Redis failures do not prevent review retrieval from SQLite.
- Cache invalidation occurs after successful review changes.
- Automated tests check important success and failure scenarios.

### Current limitations

The project is a local learning application, not a production-ready public service.

Some limitations include:

- No authentication or password management.
- No web API or graphical interface.
- No persistent notification history.
- No advanced recommendation algorithm.
- No automatic retry mechanism for SQLite lock errors.
- No automated integration tests against a live Redis server.
- No production deployment or monitoring configuration.

These are possible future improvements rather than features currently implemented.

## 9. Testing Strategy

The project uses pytest.

The test suite is organized into:

```text
tests/
├── conftest.py
├── test_users.py
├── test_media.py
└── test_reviews.py
```

The tests cover:

- User registration and retrieval.
- Duplicate user handling.
- Media creation and retrieval.
- Media search.
- Invalid media types.
- Review creation and updates.
- Duplicate review prevention.
- Rating validation.
- Top-rated media.
- Favourites.
- Recommendations.
- Notifications.
- Concurrent review submissions.

The latest recorded test run completed with **27 passing tests**.

The test fixture uses a temporary SQLite database so tests do not need to modify the main project database. Redis functions are mocked in the test fixture to avoid test operations changing the application's real Redis cache.

Redis connectivity, caching, invalidation, and fallback behaviour were also checked manually during integration.

## 10. Development Status

The following core components have been implemented:

| Component | Status |
|---|---|
| SQLite database and schema | Implemented |
| User management | Implemented |
| Media models | Implemented |
| Factory Pattern | Implemented |
| Media operations | Implemented |
| Review management | Implemented |
| Favourites | Implemented |
| Genre-based recommendations | Implemented |
| CSV bulk processing | Implemented |
| Concurrent review processing | Implemented |
| Redis caching | Implemented |
| Cache invalidation | Implemented |
| Redis failure fallback | Implemented |
| Observer Pattern notifications | Implemented |
| Automated tests | Implemented |
| CLI interface | Implemented |
| Detailed module documentation | Drafted |

The project has been functionally exercised through CLI commands and automated tests. The latest recorded test run passed all 27 tests.

## 11. Project Scope and Future Improvements

The current project demonstrates the fundamentals of a small Python backend application.

Possible future improvements include:

- User authentication and authorization.
- Persistent notifications with read/unread status.
- More advanced recommendation algorithms.
- Improved search functionality.
- Better validation and error reporting.
- Retry handling for database lock errors.
- Logging instead of relying primarily on printed messages.
- A web API using a Python web framework.
- Integration tests for Redis.
- Deployment and monitoring.

These improvements are outside the current implementation scope.

## 12. Final Summary

The Media Review and Recommendation System brings together several important backend development concepts:

- Python modular programming and object-oriented design.
- Dataclasses and inheritance.
- Factory and Observer design patterns.
- Relational database design.
- SQL queries, constraints, and relationships.
- Transactions and rollback handling.
- Concurrent task processing.
- Redis caching and cache invalidation.
- CSV processing.
- Automated testing with pytest.
- Command-line application development.

The project prioritizes understanding how these concepts work together in a functioning application rather than introducing unnecessary architectural complexity.
