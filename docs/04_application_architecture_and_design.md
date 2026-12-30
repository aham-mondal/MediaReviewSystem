# Application Architecture and Design

## 1. Introduction

Application architecture describes how the different parts of an application are organized and how they communicate with each other.

A good architecture helps developers understand:

- Where application logic belongs.
- How data moves through the application.
- Which module is responsible for a particular operation.
- How external components such as databases and caches are accessed.
- How the application can be tested and maintained.

The Media Review System uses a **simple modular architecture**. Instead of introducing multiple layers and unnecessary abstractions, related functionality is grouped into Python modules.

The main components are:

- Command-line interface.
- Operations module.
- Database module.
- Models module.
- Factory module.
- Notification module.
- Redis cache module.
- SQLite database.
- Redis server.

The architecture is intentionally kept straightforward for this project.

---

## 2. Architectural Overview

### 2.1 High-Level Architecture

The application follows this general flow:

```text
                 User
                   |
                   v
          media_review.py
          Command-Line Interface
                   |
                   v
              operations.py
          Application Operations
           /       |       \
          /        |        \
         v         v         v
    models.py  factory.py  cache.py
         |         |         |
         |         |         v
         |         |      Redis
         |         |
         v         v
             database.py
                   |
                   v
                SQLite
```

The notification module is also used by the CLI when the user requests notifications.

```text
media_review.py
       |
       v
notifications.py
       |
       v
   database.py
       |
       v
     SQLite
```

This is a conceptual view of the application's dependencies. It does not mean that every operation calls every module.

### 2.2 Main Components

| Component | File | Responsibility |
|---|---|---|
| Command-line interface | `media_review.py` | Accepts user commands and displays results |
| Application operations | `operations.py` | Performs user, media, review, favourite and recommendation operations |
| Database | `database.py` | Creates tables and provides SQLite connections |
| Models | `models.py` | Defines Python data structures for media and reviews |
| Factory | `factory.py` | Creates the appropriate media object |
| Notifications | `notifications.py` | Implements the Observer Pattern |
| Cache | `cache.py` | Reads, writes and invalidates Redis cache entries |

The database and Redis server are external data-storage components used by the Python application.

---

## 3. Command-Line Interface

### File: `media_review.py`

The CLI is the entry point through which users interact with the application.

It uses Python's `argparse` module to read command-line arguments.

For example:

```powershell
uv run python .\media_review.py --list
```

The command asks the application to display available media.

Another example:

```powershell
uv run python .\media_review.py --search "Interstellar"
```

The CLI identifies the requested operation and calls the corresponding function from the operations module.

### 3.1 Responsibilities

The CLI is responsible for:

1. Defining supported command-line arguments.
2. Reading values supplied by the user.
3. Calling the appropriate application function.
4. Displaying results.
5. Displaying messages when an operation succeeds or fails.

The project supports commands such as:

| Argument | Purpose |
|---|---|
| `--list` | Display media |
| `--search` | Search media by title |
| `--register` | Register a user |
| `--review` | Submit a review |
| `--update-review` | Update an existing review |
| `--bulk-review` | Import reviews from a CSV file |
| `--top-rated` | Display highly rated media |
| `--recommend` | Display recommendations for a user |
| `--favourite` | Add media to favourites |
| `--unfavourite` | Remove media from favourites |
| `--favourites` | Display a user's favourites |
| `--reviews` | Display reviews for a media item |
| `--notification` | Check notifications for a media item |

### 3.2 Why Separate the CLI from Operations?

The CLI handles user interaction, while `operations.py` contains the actual application operations.

For example, registering a user should not require writing the complete database insertion query inside the argument-parsing section.

Instead, the CLI calls:

```python
operations.add_user(username, email)
```

This separation makes the application easier to understand and allows operations to be tested without running the entire CLI.

---

## 4. Application Operations Module

### File: `src/mediareviewsystem/operations.py`

This is the central application-logic module.

It contains functions that perform the application's main operations.

Unlike a larger enterprise application, this project does not have separate service and repository modules. The operations module directly performs the required SQL operations using connections obtained from `database.py`.

### 4.1 Responsibilities

The module handles:

- User registration and retrieval.
- Media creation and retrieval.
- Media searching.
- Review submission.
- Review updates.
- Review retrieval.
- Top-rated media.
- Adding and removing favourites.
- Retrieving favourites.
- Generating recommendations.
- Redis cache integration for media reviews.

### 4.2 Example: User Registration

The CLI calls:

```python
operations.add_user(username, email)
```

The operation obtains a database connection and executes an SQL statement.

Conceptually:

```text
CLI receives username and email
             |
             v
      add_user()
             |
             v
    get_connection()
             |
             v
      SQLite INSERT
             |
             v
          Commit
             |
             v
      Return user ID
```

The function is responsible for the database operation and its connection lifecycle.

### 4.3 Why Use One Operations Module?

For this project's current size, a single operations module keeps the implementation easy to navigate.

A larger application could divide these functions into separate modules, for example:

- `user_operations.py`
- `media_operations.py`
- `review_operations.py`
- `recommendation_operations.py`

However, introducing that separation is not necessary for the current implementation.

The important point is that related operations are grouped together and the responsibilities of other modules remain clear.

---

## 5. Models Module

### File: `src/mediareviewsystem/models.py`

Models define the structure of the Python objects used by the application.

The project uses Python dataclasses.

A dataclass automatically provides useful methods such as an initializer and a readable representation.

### 5.1 Media Model

The base media model contains fields common to all media types.

```python
from dataclasses import dataclass

@dataclass
class Media:
    title: str
    genre: str
    release_year: int
    description: str
```

Movies, web shows and songs share these attributes.

### 5.2 Specialized Media Models

The project defines specialized models by inheriting from `Media`.

```python
@dataclass
class Movie(Media):
    director: str
    runtime_minutes: int


@dataclass
class WebShow(Media):
    creator: str
    seasons: int
    episodes: int


@dataclass
class Song(Media):
    artist: str
    duration_seconds: int
    album: str | None = None
```

This is an example of inheritance.

The specialized models reuse the common attributes defined by the base class and add fields specific to their media type.

### 5.3 Review Model

The review model represents a review in Python.

```python
@dataclass
class Review:
    user_id: int
    media_id: int
    rating: int
    review_text: str = ""
```

It contains the information needed to represent a review.

### 5.4 Why Use Dataclasses?

Without a dataclass, we would need to write an initializer manually:

```python
class Review:
    def __init__(self, user_id, media_id, rating, review_text=""):
        self.user_id = user_id
        self.media_id = media_id
        self.rating = rating
        self.review_text = review_text
```

A dataclass generates this repetitive initialization code automatically.

Benefits include:

- Less boilerplate.
- Readable model definitions.
- Clear representation of object attributes.
- Convenient object creation.

### 5.5 Important Limitation

The models describe the structure of objects. They do not automatically validate every business rule.

For example, defining:

```python
rating: int
```

does not guarantee that the rating is between 1 and 5.

Business validation and database constraints are separate responsibilities.

---

## 6. Factory Pattern

### File: `src/mediareviewsystem/factory.py`

The project uses the Factory Pattern to create the correct media object based on the supplied media type.

### 6.1 What Problem Does a Factory Solve?

The application supports different media types:

- Movie
- Web show
- Song

Each type has different attributes.

For example:

- A movie has a director and runtime.
- A web show has a creator, seasons and episodes.
- A song has an artist and duration.

The application needs to create the correct Python object depending on the media type.

### 6.2 Factory Implementation

The project implements this using a simple function:

```python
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
```

### 6.3 Understanding `**details`

The `**` operator unpacks a dictionary into keyword arguments.

For example:

```python
details = {
    "title": "Interstellar",
    "genre": "Sci-Fi",
    "release_year": 2014,
    "description": "A science fiction film",
    "director": "Christopher Nolan",
    "runtime_minutes": 169
}
```

Calling:

```python
Movie(**details)
```

is equivalent to:

```python
Movie(
    title="Interstellar",
    genre="Sci-Fi",
    release_year=2014,
    description="A science fiction film",
    director="Christopher Nolan",
    runtime_minutes=169
)
```

### 6.4 How the Factory Is Used

The `add_media()` function in `operations.py` calls the factory.

```text
add_media(media_type, details)
              |
              v
      create_media()
              |
       +------+------+
       |      |      |
       v      v      v
     Movie  WebShow  Song
       |
       v
 Insert media into SQLite
       |
       v
 Insert subtype-specific data
```

The resulting object is used to obtain the attributes required for database insertion.

### 6.5 Advantages

- Centralizes media-object creation.
- Keeps media-type selection out of the main insertion workflow.
- Makes it easier to add another media type later.
- Keeps object creation readable.

### 6.6 Trade-offs

The current factory uses simple conditional statements.

This is suitable for three media types.

If the application supported many more types or dynamically loaded media classes, a more extensible factory could be considered.

That additional complexity is unnecessary for the current project.

---

## 7. Database Module

### File: `src/mediareviewsystem/database.py`

The database module handles SQLite database initialization and connection creation.

### 7.1 Responsibilities

It is responsible for:

1. Defining the database file path.
2. Creating the database directory when necessary.
3. Opening SQLite connections.
4. Enabling foreign-key enforcement for each connection.
5. Creating the required database tables.

### 7.2 Database Path

The project uses `pathlib.Path` to build the database path relative to the project directory.

This avoids depending on the terminal's current working directory.

The database is stored at:

```text
MediaReviewSystem/
    data/
        media_reviews.db
```

### 7.3 Connection Creation

The project uses a normal connection function:

```python
def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")

    return connection
```

The function returns a regular SQLite connection.

**It is not a context manager and does not automatically commit or close the connection.**

The function that obtains the connection is responsible for committing or rolling back its transaction and closing the connection.

### 7.4 Why Enable Foreign Keys?

SQLite foreign-key enforcement must be enabled for each connection.

The following statement enables it:

```sql
PRAGMA foreign_keys = ON;
```

This allows SQLite to enforce relationships between tables.

For example, a review should reference an existing user and an existing media item.

### 7.5 Database Initialization

The `initialize_database()` function creates the tables using `CREATE TABLE IF NOT EXISTS`.

This allows the application to initialize the schema without recreating tables that already exist.

Important distinction:

`CREATE TABLE IF NOT EXISTS` does not modify an existing table to match a newer schema. Schema changes require an explicit migration or alteration strategy.

---

## 8. Cache Module

### File: `src/mediareviewsystem/cache.py`

The cache module connects the application to Redis.

Redis is used to cache reviews associated with a media item.

### 8.1 Why Use Caching?

Without caching, every request for a media item's reviews would require a SQLite query.

If the same information is requested repeatedly, this creates unnecessary database work.

Caching stores frequently requested results temporarily.

```text
       Request reviews
              |
              v
       Check Redis cache
          /       \
       Found     Not found
         |          |
         v          v
     Return      Query SQLite
     cached          |
     result          v
                 Store in Redis
                     |
                     v
                 Return result
```

### 8.2 Cache Expiration

The project stores cached reviews with a time-to-live of 300 seconds.

```python
connection.set(
    f"reviews:{media_id}",
    json.dumps(reviews),
    ex=300
)
```

The key is specific to a media item.

For example:

```text
reviews:1
reviews:2
reviews:3
```

After the expiration period, Redis automatically removes the expired key.

### 8.3 Why Convert Reviews to JSON?

Redis stores the review result as a JSON string.

The application uses:

```python
json.dumps(reviews)
```

to serialize the result before storing it.

When reading the cached value, it uses:

```python
json.loads(cached_reviews)
```

to convert the JSON string back into Python data.

### 8.4 Cache Invalidation

When a review is added or updated, the corresponding cached reviews may become outdated.

The application therefore deletes the relevant cache key.

```text
Review added or updated
          |
          v
Clear reviews:<media_id>
          |
          v
Next review request
          |
          v
Fetch fresh data from SQLite
          |
          v
Populate Redis again
```

### 8.5 Redis Failure Handling

The cache module catches Redis connection errors.

If Redis is unavailable:

- The application can still fetch reviews from SQLite.
- Caching is skipped.
- The application prints a warning.

This is called graceful degradation: an optional performance feature can fail without making the core review-reading operation unavailable.

---

## 9. Notification Module and Observer Pattern

### File: `src/mediareviewsystem/notifications.py`

The notification module implements the Observer Pattern.

The purpose is to notify users when another user reviews media that they have favourited.

### 9.1 What Is the Observer Pattern?

The Observer Pattern defines a relationship between:

- A subject that manages observers.
- Observers that receive notifications when the subject notifies them.

In this project:

- `NotificationManager` acts as the subject.
- `User` acts as an observer.
- `subscribe()` registers an observer.
- `notify()` sends the notification to registered observers.
- `update()` defines what an observer does when notified.

### 9.2 Simplified Flow

```text
       Review submitted
              |
              v
   Check users who favourited
       the media item
              |
              v
   Exclude the reviewing user
              |
              v
     Create NotificationManager
              |
              v
      Subscribe User objects
              |
              v
          notify()
              |
              v
       User.update()
              |
              v
     Print notification
```

### 9.3 Why Use the Observer Pattern?

It separates the act of notifying users from the code that identifies which users should receive notifications.

The notification manager does not need to know the internal implementation of every observer. It calls the observer's `update()` method.

### 9.4 Current Limitation

Notifications are currently printed to the terminal.

The application does not persist notification records in a separate database table.

It also does not track whether a notification has already been read or delivered.

Therefore, checking notifications again can display the same notification again.

Persistent notifications and read status could be added as future enhancements.

---

## 10. Application Execution Flow

This section explains how the modules work together during common operations.

### 10.1 Listing Media

Command:

```powershell
uv run python .\media_review.py --list
```

Execution flow:

1. The user executes the command.
2. `argparse` reads `--list`.
3. The CLI calls `operations.list_media()`.
4. The operation obtains a SQLite connection.
5. It executes a SELECT query.
6. The result is returned.
7. The CLI displays the media records.

### 10.2 Adding Media

Conceptual execution flow:

1. The CLI receives the media type and its details.
2. The operations module calls `create_media()`.
3. The factory creates a Movie, WebShow or Song object.
4. The operations module obtains a database connection.
5. It inserts common attributes into the `media` table.
6. It inserts type-specific attributes into the corresponding subtype table.
7. The transaction is committed if both insertions succeed.
8. The connection is closed.

The parent and subtype insertions belong to the same transaction so that the application does not intentionally leave a partially created media record.

### 10.3 Submitting a Review

Command:

```powershell
uv run python .\media_review.py --review 1 5 "Excellent movie" --user-id 1
```

Execution flow:

1. The CLI reads the media ID, rating, comment and user ID.
2. The CLI calls `operations.add_review()`.
3. The operation obtains a database connection.
4. It inserts the review using a parameterized SQL query.
5. SQLite enforces the table constraints.
6. The transaction is committed.
7. The corresponding Redis cache key is invalidated.
8. The operation returns the inserted review ID.
9. The CLI displays the result.

### 10.4 Retrieving Reviews

Execution flow:

1. The CLI calls `operations.get_media_reviews()`.
2. The operation checks Redis.
3. If the cached value exists, it is returned.
4. Otherwise, the operation queries SQLite.
5. The result is stored in Redis.
6. The result is returned to the CLI.

---

## 11. Project Directory Structure

The simplified project structure is:

```text
MediaReviewSystem/
|
|-- media_review.py
|-- pyproject.toml
|-- uv.lock
|-- README.md
|-- reviews.csv
|
|-- data/
|   `-- media_reviews.db
|
|-- src/
|   `-- mediareviewsystem/
|       |-- __init__.py
|       |-- database.py
|       |-- models.py
|       |-- factory.py
|       |-- operations.py
|       |-- notifications.py
|       `-- cache.py
|
|-- tests/
|   |-- conftest.py
|   |-- test_users.py
|   |-- test_media.py
|   `-- test_reviews.py
|
`-- docs/
    |-- 01_project_overview.md
    |-- 02_database_and_user_management.md
    |-- 03_media_catalog_and_factory.md
    |-- 04_application_architecture_and_design.md
    |-- 05_review_management.md
    |-- 06_favourites_and_recommendation_engine.md
    |-- 07_notification_system.md
    |-- 08_bulk_csv_processing.md
    |-- 09_redis_caching.md
    |-- 10_transactions_and_concurrent_operations.md
    |-- 11_testing_strategy.md
    `-- 12_project_decisions.md
```

The `.venv`, `.git`, and other generated or local development folders are omitted from this conceptual structure.

---

## 12. Architectural Design Principles

Even though the application uses a simple architecture, several important software design principles are applied.

### 12.1 Separation of Concerns

Separation of concerns means that different parts of an application should handle different responsibilities.

Examples:

- The CLI handles user interaction.
- The database module handles connection creation and initialization.
- The factory creates media objects.
- The cache module handles Redis operations.
- The notification module handles observer notifications.

This prevents unrelated responsibilities from being mixed together.

### 12.2 Single Responsibility Principle

The Single Responsibility Principle states that a module or class should have one main reason to change.

Examples:

- `factory.py` changes when media-object creation needs to change.
- `cache.py` changes when Redis caching behaviour needs to change.
- `notifications.py` changes when notification behaviour needs to change.

The operations module contains several related application operations. It is intentionally broader than a narrowly defined service or repository class, which is a trade-off of the project's simplified architecture.

### 12.3 Don't Repeat Yourself (DRY)

DRY means avoiding unnecessary duplication of logic.

Examples in the project:

- `get_connection()` centralizes SQLite connection setup.
- `create_media()` centralizes media-object creation.
- Cache functions centralize Redis access and error handling.

If every function independently created a Redis client or repeated the same media-type selection logic, the code would become harder to maintain.

### 12.4 High Cohesion

High cohesion means that the responsibilities inside a module are closely related.

For example, Redis connection creation, cache retrieval, cache storage and cache invalidation all belong in `cache.py`.

They are different operations, but they all concern caching.

### 12.5 Low Coupling

Low coupling means reducing unnecessary dependencies between components.

The factory imports the media models it needs, while the CLI calls operations instead of containing all database queries itself.

The modules still depend on one another where necessary, but responsibilities are kept clear.

---

## 13. Architectural Trade-offs

The project deliberately uses a simpler architecture rather than a fully layered enterprise architecture.

| Design decision | Advantage | Trade-off |
|---|---|---|
| One operations module | Easy to navigate | Can grow large |
| Direct SQL in operations | Easy to follow and debug | Database logic is not separately abstracted |
| Simple factory function | Minimal code | Conditional branches grow with media types |
| Dataclasses | Less boilerplate | Do not enforce all business rules |
| SQLite | Simple setup and local persistence | Limited write concurrency compared with server databases |
| Redis cache | Faster repeated reads | Requires cache invalidation |
| In-memory notifications | Easy Observer Pattern demonstration | No persistent history or read status |

These trade-offs are acceptable for the current project scope.

A design should be as simple as possible while still meeting the requirements.

---

## 14. Current Architectural Limitations

The following are limitations of the current implementation, not features that have already been implemented.

1. **Operations module size:** User, media, review and recommendation functions are grouped in one file.
2. **No dedicated service layer:** Business operations are implemented directly in `operations.py`.
3. **No dedicated repository layer:** SQL queries are also located in `operations.py`.
4. **No authentication system:** Supplying a user ID is not proof of identity.
5. **No persistent notifications:** Notifications are printed rather than stored.
6. **No notification read status:** Repeated checks may show the same notifications.
7. **Redis dependency:** Redis is optional for review retrieval, but it is still an external component that must be managed if caching is desired.
8. **Limited SQLite write concurrency:** Multiple workers can submit work, but SQLite serializes writes.
9. **Limited input validation:** The application does not implement a complete production-grade validation and security layer.

---

## 15. Future Architectural Improvements

If the project grows, the architecture could be improved gradually.

Possible improvements include:

### 15.1 Split Operations by Feature

The operations module could be divided into smaller modules.

For example:

```text
mediareviewsystem/
    |-- user_operations.py
    |-- media_operations.py
    |-- review_operations.py
    `-- recommendation_operations.py
```

This would make individual feature areas easier to maintain.

### 15.2 Introduce a Repository Layer

A repository layer could contain SQL queries and database access.

The application logic would call repository functions instead of executing SQL directly.

This can be useful when:

- The project becomes larger.
- Multiple storage systems are introduced.
- Database access needs to be reused in many places.

### 15.3 Introduce a Service Layer

A service layer could coordinate business workflows that involve multiple operations.

It is not required by the current implementation.

### 15.4 Persistent Notifications

A notifications table could store:

- Notification ID.
- Recipient user ID.
- Related media ID.
- Triggering user ID.
- Notification message.
- Creation timestamp.
- Read status.

This would support notification history and unread notifications.

### 15.5 Authentication and Authorization

A production application should verify user identity and ensure that users can only perform permitted actions.

The current CLI's user ID argument does not provide authentication.

### 15.6 Production Database

If the application becomes a multi-user service with heavier concurrent writes, PostgreSQL could be considered instead of SQLite.

The current SQLite database is appropriate for the local project.

---

## 16. Interview and Whiteboard Questions

### Q1. What architecture does this project use?

It uses a simple modular architecture. The CLI handles interaction, the operations module handles application operations, and separate modules handle database access, models, factory creation, caching and notifications.

### Q2. Why did you not create separate service and repository layers?

The project is intentionally kept beginner-friendly and small. A single operations module makes the current workflows easy to understand. Separate layers could be introduced if the application grows.

### Q3. What is the responsibility of `operations.py`?

It contains the main application operations, including user management, media management, reviews, favourites and recommendations. It also coordinates database and cache operations where required.

### Q4. What is the Factory Pattern?

The Factory Pattern centralizes object creation. In this project, `create_media()` chooses and creates a Movie, WebShow or Song object based on the media type.

### Q5. Why use dataclasses?

Dataclasses reduce boilerplate by automatically generating common methods such as `__init__`. They also make the structure of model objects clear.

### Q6. What is the difference between a model and a database table?

A model is a Python representation of data. A database table stores persistent records. A model object can be used to organize data before it is inserted into or after it is retrieved from the database.

### Q7. Is `get_connection()` a context manager?

No. It returns a normal SQLite connection. The calling function manages commit, rollback and connection closure.

### Q8. Why is foreign-key enforcement enabled in `get_connection()`?

SQLite foreign-key enforcement is connection-specific. Enabling it for every connection ensures that SQLite checks the defined foreign-key relationships.

### Q9. Why use Redis if SQLite already stores reviews?

SQLite is the persistent source of truth. Redis temporarily stores frequently requested review results to reduce repeated database queries.

### Q10. What happens if Redis becomes unavailable?

The cache functions catch Redis errors. Review retrieval can fall back to SQLite, so the core read operation can continue without Redis.

### Q11. What is cache invalidation?

Cache invalidation means removing or updating cached data when the underlying source data changes. The project deletes the relevant review cache key after a review is added or updated.

### Q12. Which design pattern is used for notifications?

The Observer Pattern. `NotificationManager` maintains observers and calls their `update()` methods when sending notifications.

### Q13. What is the difference between high cohesion and low coupling?

High cohesion means that related responsibilities are grouped together. Low coupling means that components have fewer unnecessary dependencies on each other.

### Q14. What is the main architectural trade-off in this project?

The project prioritizes simplicity and readability over extensive separation into service and repository layers. This is appropriate for its current scope, but a larger application could benefit from further modularization.

### Q15. How would you explain the architecture in a whiteboard interview?

I would begin with the CLI as the entry point. The CLI calls functions in the operations module. The operations module uses the database module for SQLite connections, the factory and model modules for media objects, and the cache module for Redis. The notification module implements the Observer Pattern. This keeps the project modular without introducing unnecessary layers.