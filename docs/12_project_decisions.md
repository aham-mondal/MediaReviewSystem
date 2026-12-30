# Project Decision Log

## 1. Introduction

This document records the important technical and architectural decisions made while developing the Media Review and Recommendation System.

A decision log helps developers understand:

- Why a particular technology was selected.
- Which alternatives were considered.
- What benefits the selected approach provides.
- What limitations or trade-offs remain.
- Why the implementation follows its current structure.

The purpose is not to claim that every decision is perfect. It is to explain why the selected approach is appropriate for the current project scope.

---

## Decision 001 — Primary Database

**Status:** Accepted

### Context

The application needs to store structured information about:

- Users.
- Media items.
- Movies.
- Web shows.
- Songs.
- Reviews.
- Favourites.

These records have relationships with one another. For example, a review belongs to a user and a media item.

We needed a database that could store this information reliably without introducing unnecessary infrastructure.

### Decision

We selected **SQLite** as the primary database.

### Alternatives considered

| Database | Consideration |
|---|---|
| SQLite | Lightweight, relational, file-based database |
| MySQL | Relational database requiring a database server |
| PostgreSQL | Relational database with extensive production capabilities |
| MongoDB | Document-oriented NoSQL database |

### Reasons for choosing SQLite

1. No separate database server is required.
2. It supports SQL queries.
3. It supports primary keys and foreign keys.
4. It supports transactions.
5. It is easy to configure and run locally.
6. It is sufficient for the current project scope.

### Implementation

The database file is:

```text
data/media_reviews.db
```

Python connects to it using the built-in `sqlite3` module.

The connection function is implemented in:

```text
src/mediareviewsystem/database.py
```

### Trade-offs

SQLite is convenient for a local application, but it has limitations for workloads with many simultaneous writers.

SQLite allows multiple readers but serializes write transactions.

For a larger multi-user production application, PostgreSQL or another server-based relational database could be considered.

### Final justification

SQLite keeps the project simple while providing the relational database features required by the application.

---

## Decision 002 — Media Data Model

**Status:** Accepted

### Context

The application supports three types of media:

- Movies.
- Web shows.
- Songs.

All three share some attributes, but each type also has specific attributes.

For example:

| Common attributes | Movie-specific | Web-show-specific | Song-specific |
|---|---|---|---|
| Title | Director | Creator | Artist |
| Genre | Runtime | Seasons | Duration |
| Release year | | Episodes | Album |
| Description | | | |

We needed a database design that avoided storing unrelated fields in every media record.

### Decision

We selected a shared `media` table with three separate subtype tables:

```text
media
  |
  |-- movies
  |
  |-- web_shows
  |
  |-- songs
```

### Database structure

**Parent table: `media`**

Stores common attributes such as:

- `media_id`
- `title`
- `media_type`
- `genre`
- `release_year`
- `description`

**Subtype tables:**

- `movies`
- `web_shows`
- `songs`

Each subtype table references the corresponding media record.

### Why not use one large table?

A single table containing every possible attribute would require many columns that are irrelevant to particular media types.

For example, a song does not need a movie director or a web-show season count.

Separate subtype tables keep the data model clearer.

### Why not create three completely independent tables?

That would duplicate common attributes and make operations involving all media types more complicated.

A shared parent table allows common media operations to work with one table.

### Python implementation

Media models are defined in:

```text
src/mediareviewsystem/models.py
```

The Factory implementation is in:

```text
src/mediareviewsystem/factory.py
```

The `create_media()` function creates the appropriate model based on the supplied media type.

### Trade-offs

The design requires an insertion into the parent table and then the relevant subtype table.

Both operations must succeed together.

The application handles this using a transaction.

### Final justification

The shared-parent and subtype-table design avoids unnecessary duplication while allowing each media type to have its own attributes.

---

## Decision 003 — Duplicate Review Prevention

**Status:** Accepted

### Context

A user should be able to submit one review for a particular media item.

However, a user should not be able to create multiple review records for the same media item.

For example:

```text
User 1 + Media 10 = One review
```

The user should be able to update that review rather than create another one.

### Decision

We enforce duplicate review prevention using a composite UNIQUE constraint.

```sql
UNIQUE(user_id, media_id)
```

### Why use a composite constraint?

A composite constraint applies uniqueness to a combination of columns.

In this case, the combination of `user_id` and `media_id` must be unique.

The same user can review different media items.

Different users can review the same media item.

Only duplicate combinations are rejected.

### Example

| user_id | media_id | Allowed? |
|---:|---:|---|
| 1 | 10 | Yes |
| 1 | 11 | Yes |
| 2 | 10 | Yes |
| 1 | 10 | No — duplicate |

### Why enforce this in the database?

Application-level checks alone are insufficient.

Two requests could attempt to insert the same review before either request sees the other's committed record.

The database constraint provides the final protection.

### Updating an existing review

The application provides an `update_review()` operation.

This allows a user to change an existing rating or comment without creating another review record.

### Trade-offs

The database may raise an integrity error when a duplicate is inserted.

The application must handle that error appropriately.

### Final justification

The composite UNIQUE constraint protects the review rule at the database level, including when multiple requests are involved.

---

## Decision 004 — Bulk CSV Processing

**Status:** Accepted

### Context

Users may need to submit multiple reviews without executing the review command separately for every record.

A CSV file provides a simple format for supplying multiple review records.

### Decision

We implemented bulk review processing using Python's built-in `csv` module and `ThreadPoolExecutor`.

### Input format

The CSV file contains:

```csv
media_id,rating,comment
1,5,Excellent movie
2,4,Interesting story
3,5,Great song
```

The user supplies the CSV file and user ID through the CLI.

Example:

```powershell
uv run python .\media_review.py --bulk-review reviews.csv --user-id 4
```

### Why use the CSV module?

Python provides built-in support for reading CSV files.

No additional CSV-processing dependency is required.

### Why use ThreadPoolExecutor?

`ThreadPoolExecutor` allows multiple review-processing tasks to be submitted to a pool of worker threads.

Each task uses the existing review operation.

This avoids duplicating review insertion logic inside the CSV importer.

### Transaction behaviour

Each call to `add_review()` manages its own database operation and transaction.

Consequently, a successful review can remain committed even if another row fails.

This provides per-review transaction behaviour rather than one transaction for the entire CSV file.

### Important SQLite consideration

Using multiple threads does not mean SQLite performs multiple writes simultaneously.

SQLite serializes write transactions.

The threads allow tasks to be scheduled concurrently, but SQLite still controls access to the database.

### Trade-offs

- Threading adds some complexity.
- SQLite write contention can limit performance.
- A failed row does not automatically roll back other successfully committed rows.
- Very large imports may require a different batching strategy.

### Final justification

The implementation reuses existing review functionality and supports bulk processing without creating a separate database insertion path.

---

## Decision 005 — Caching

**Status:** Accepted

### Context

Retrieving reviews repeatedly from SQLite can create unnecessary database work.

The application needs a way to reuse recently retrieved review data.

### Decision

We integrated **Redis** as a cache while retaining SQLite as the primary database.

### Why Redis?

Redis stores data in memory and supports fast key-based retrieval.

It is suitable for caching frequently requested data.

### Cache key format

The application uses:

```text
reviews:{media_id}
```

Example:

```text
reviews:1
reviews:2
reviews:3
```

Each key stores the cached reviews for a particular media item.

### Cache strategy

The application follows the cache-aside approach.

**Read flow:**

1. Check Redis for the review data.
2. If the data exists, return the cached result.
3. If it does not exist, retrieve reviews from SQLite.
4. Store the retrieved result in Redis.
5. Return the result.

### Time To Live

Cached review data has a TTL of 300 seconds.

```python
connection.set(
    f"reviews:{media_id}",
    json.dumps(reviews),
    ex=300
)
```

After the TTL expires, Redis removes the key automatically.

### Cache invalidation

When a review is successfully added or updated, the corresponding cached review data is deleted.

This prevents the application from continuing to serve an outdated cached result.

### Why not use Redis as the primary database?

SQLite stores the application's persistent records.

Redis is used only as a performance optimization.

The application should continue to function if Redis becomes unavailable.

### Failure handling

The implementation catches Redis errors.

If Redis is unavailable:

- Review retrieval falls back to SQLite.
- Cache writes are skipped.
- Cache invalidation may be skipped, with a warning.

The SQLite database remains the source of truth.

### Trade-offs

- Redis requires additional infrastructure.
- Cache invalidation introduces extra logic.
- Cached data can become stale if invalidation fails.
- Redis and SQLite need separate operational monitoring in a production environment.

### Final justification

Redis improves repeated review retrieval while SQLite remains responsible for persistent data.

---

## Decision 006 — Notification Architecture

**Status:** Accepted

### Context

Users should receive a notification when another user reviews media they have favourited.

The system needs to identify the affected users and notify them.

### Decision

We implemented the **Observer Design Pattern** using Python classes.

### Why Observer?

The Observer Pattern allows one object to notify other objects when an event occurs.

In our application:

- `NotificationManager` acts as the subject or publisher.
- `User` acts as the observer.
- `subscribe()` registers an observer.
- `notify()` calls the observers' update methods.

### Implementation

The notification implementation is in:

```text
src/mediareviewsystem/notifications.py
```

The notification workflow:

1. Retrieve users who favourited the specified media.
2. Retrieve other users who reviewed that media.
3. Exclude the reviewer from their own notification.
4. Create an observer for each notification recipient.
5. Notify the observer.

### Why not introduce a message broker?

A message broker such as RabbitMQ or Kafka would introduce additional infrastructure and configuration.

The current project only needs straightforward synchronous notification behaviour.

The Observer Pattern is sufficient for the current scope.

### Important limitation

The current notification system is in-memory.

It does not maintain a persistent notifications table.

It does not track whether a notification has been read.

Repeated notification checks can therefore display the same notification again.

### Future possibility

If persistent notification history becomes necessary, the application could introduce:

- A notifications table.
- Read/unread status.
- Notification timestamps.
- A background notification worker.

These are possible extensions, not current features.

### Final justification

The Observer Pattern demonstrates event-based communication without introducing unnecessary infrastructure.

---

## 7. Additional Architectural Decisions

The six decisions above describe the main technology and design choices. The following implementation decisions are also important.

### 7.1 Keep the architecture simple

**Decision:** Keep the project in a small number of straightforward Python modules.

The project uses:

```text
src/mediareviewsystem/
├── database.py
├── models.py
├── factory.py
├── operations.py
├── notifications.py
└── cache.py
```

The CLI entry point is:

```text
media_review.py
```

We did not introduce separate service and repository directory layers.

**Reason:** The project is a learning-oriented application. Direct operations in `operations.py` make the database workflows easier to understand and explain.

**Trade-off:** If the application grows substantially, splitting operations into dedicated modules may become useful.

### 7.2 Use parameterized SQL

**Decision:** Use parameterized SQL queries when passing user-supplied values.

Example:

```python
connection.execute(
    "SELECT * FROM users WHERE user_id = ?",
    (user_id,)
)
```

**Reason:** Parameterized queries separate SQL instructions from data values and help prevent SQL injection.

### 7.3 Explicit connection handling

**Decision:** Use a straightforward connection function and explicitly commit, roll back, and close connections in database operations.

**Reason:** This keeps connection and transaction behaviour visible to a beginner reading the code.

**Trade-off:** Every operation must manage cleanup correctly. A future refactor could introduce a carefully designed reusable connection-management helper.

### 7.4 Keep tests separate from application data

**Decision:** Use a temporary SQLite database for automated tests.

**Reason:** Tests should not modify the application's actual database.

The test fixture also isolates Redis calls so ordinary automated tests do not use production cache keys.

### 7.5 Keep the CLI as the application entry point

**Decision:** Use `argparse` in `media_review.py`.

**Reason:** The command-line interface provides a straightforward way to expose the application's functionality without introducing a web framework.

---

## 8. Summary of Decisions

| No. | Area | Selected approach | Main reason |
|---:|---|---|---|
| 001 | Primary database | SQLite | Simple relational persistence |
| 002 | Media model | Parent and subtype tables | Shared and type-specific attributes |
| 003 | Duplicate reviews | Composite UNIQUE constraint | Database-level protection |
| 004 | Bulk processing | CSV and ThreadPoolExecutor | Reuse review operations |
| 005 | Caching | Redis cache-aside | Faster repeated reads |
| 006 | Notifications | Observer Pattern | Simple event notification |
| 007 | Architecture | Simple Python modules | Readability and learning |
| 008 | SQL security | Parameterized queries | Reduce SQL injection risk |
| 009 | Testing | Temporary SQLite database | Test isolation |
| 010 | Interface | argparse CLI | Simple application interaction |

## 9. Final Project Design Position

The Media Review and Recommendation System deliberately uses a straightforward architecture.

It combines:

- Python for application logic.
- SQLite for persistent relational data.
- Redis for review caching.
- Dataclasses for media and review models.
- Factory Pattern for creating media objects.
- Observer Pattern for notifications.
- ThreadPoolExecutor for bulk review processing.
- pytest for automated testing.
- argparse for command-line interaction.

The project prioritizes understandable implementation, clear database relationships, and demonstrable design patterns.

The architecture is intentionally not presented as a large-scale production microservice system. It is a compact application that demonstrates practical software development concepts while leaving room for future improvements.