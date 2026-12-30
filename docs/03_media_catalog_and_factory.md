# Media Catalog and Factory Pattern

## 1. Scope

The Media Review and Recommendation System supports three media categories:

- Movies
- Web shows
- Songs

The media catalog uses:

- A shared `media` table for common attributes.
- Separate subtype tables for type-specific attributes.
- Python dataclasses to represent media objects.
- A Factory function to create the appropriate media object.
- SQLite operations to persist and retrieve media information.

The implementation is intentionally straightforward. Media creation and retrieval operations are handled directly in `operations.py`, rather than through separate service and repository modules.

This document explains the actual implementation, the reasoning behind its design, and possible future improvements.

---

## 2. Media Domain Model

### 2.1 Common attributes

All three media categories share the following attributes:

| Attribute | Description | Example |
|---|---|---|
| `title` | Name of the media | Interstellar |
| `genre` | Media category or genre | Sci-Fi |
| `release_year` | Year of release | 2014 |
| `description` | Short description | A journey through space |

### 2.2 Type-specific attributes

Each category also has attributes that are specific to it.

| Media type | Additional attributes |
|---|---|
| Movie | `director`, `runtime_minutes` |
| Web show | `creator`, `seasons`, `episodes` |
| Song | `artist`, `duration_seconds`, `album` |

For example:

A movie needs a director and runtime, whereas a song needs an artist and duration.

These differences influence how the media information is stored in the database.

---

## 3. Relational Database Design

The project uses one common table and three subtype tables.

### 3.1 Why use separate tables?

Consider an alternative design where every media category is stored in one large table:

```sql
CREATE TABLE media (
    media_id INTEGER PRIMARY KEY,
    title TEXT,
    media_type TEXT,
    genre TEXT,
    release_year INTEGER,
    description TEXT,
    director TEXT,
    runtime_minutes INTEGER,
    creator TEXT,
    seasons INTEGER,
    episodes INTEGER,
    artist TEXT,
    duration_seconds INTEGER,
    album TEXT
);
```

This approach introduces many columns that are irrelevant to particular media types.

For example:

- A movie does not need an artist or album.
- A song does not need a director or number of seasons.
- A web show does not need a movie runtime.

Many columns would therefore contain NULL values.

Our implementation separates common attributes from subtype-specific attributes.

### 3.2 Shared `media` table

The shared table stores the attributes common to every media item.

Its important columns are:

| Column | Purpose |
|---|---|
| `media_id` | Primary key identifying the media |
| `title` | Media title |
| `media_type` | Identifies movie, web show, or song |
| `genre` | Genre of the media |
| `release_year` | Release year |
| `description` | Media description |

The database restricts the supported media types using a CHECK constraint:

```sql
CHECK(media_type IN ('movie', 'web_show', 'song'))
```

This prevents unsupported category values from being inserted into the shared table.

### 3.3 Subtype tables

The project maintains three subtype tables.

**Movies**

Stores:

- `media_id`
- `director`
- `runtime_minutes`

**Web shows**

Stores:

- `media_id`
- `creator`
- `seasons`
- `episodes`

**Songs**

Stores:

- `media_id`
- `artist`
- `duration_seconds`
- `album`

Each subtype table uses `media_id` as its primary key and foreign key referencing the shared `media` table.

### 3.4 Understanding the primary key and foreign key relationship

Consider a movie:

```text
media
-------------------------------
media_id | title       | type
1        | Interstellar| movie

movies
-------------------------------
media_id | director          | runtime_minutes
1        | Christopher Nolan | 169
```

The same `media_id` appears in both tables.

It connects the common information with the movie-specific information.

Using `media_id` as the primary key in the subtype table means that the same parent media item cannot have multiple rows in that particular subtype table.

### 3.5 ON DELETE CASCADE

The subtype tables use foreign-key relationships with `ON DELETE CASCADE`.

This means deleting a parent media record automatically deletes its corresponding subtype record when foreign-key enforcement is enabled.

For example, deleting media ID 1 also removes the movie row referencing media ID 1.

This helps prevent orphaned subtype records.

### 3.6 Important integrity limitation

The current schema does not guarantee that every row in `media` has exactly one matching subtype record.

For example, it does not automatically prevent:

- A movie record from existing without a corresponding `movies` row.
- A media item from having records in multiple subtype tables.
- A media item's type from being changed without updating its subtype data.

The application follows the correct insertion workflow, but the database does not enforce every possible subtype relationship.

These are potential improvements rather than existing guarantees.

---

## 4. Python Dataclass Models

The media models are defined in:

`src/mediareviewsystem/models.py`

The project uses Python's `dataclasses` module.

### 4.1 What is a dataclass?

A dataclass is a Python class designed primarily to store data.

The `@dataclass` decorator automatically generates commonly needed methods, including an initializer.

For example:

```python
from dataclasses import dataclass

@dataclass
class Media:
    title: str
    genre: str
    release_year: int
    description: str
```

Without the dataclass decorator, we would normally need to write an `__init__()` method ourselves.

### 4.2 Base Media class

`Media` contains the attributes shared by all media types.

```python
@dataclass
class Media:
    title: str
    genre: str
    release_year: int
    description: str
```

### 4.3 Movie class

```python
@dataclass
class Movie(Media):
    director: str
    runtime_minutes: int
```

The `Movie` class inherits the common attributes from `Media` and adds movie-specific attributes.

### 4.4 WebShow class

```python
@dataclass
class WebShow(Media):
    creator: str
    seasons: int
    episodes: int
```

### 4.5 Song class

```python
@dataclass
class Song(Media):
    artist: str
    duration_seconds: int
    album: str | None = None
```

The album is optional because its default value is `None`.

### 4.6 Understanding inheritance

The specialized classes inherit from `Media`.

For example:

```python
movie = Movie(
    title="Interstellar",
    genre="Sci-Fi",
    release_year=2014,
    description="A journey through space and time.",
    director="Christopher Nolan",
    runtime_minutes=169
)
```

The resulting object contains all six attributes.

Inheritance avoids repeating the common media fields in every specialized class.

### 4.7 Important distinction: type annotations are not validation

Consider:

```python
runtime_minutes: int
```

This annotation communicates that the field is intended to contain an integer.

However, Python dataclasses do not automatically enforce the declared type at runtime.

Similarly, defining a field as an integer does not automatically guarantee that its value is positive.

Input validation and database constraints must be considered separately.

---

## 5. Factory Pattern

The Factory Pattern is used to centralize object creation.

In this project, the Factory is implemented in:

`src/mediareviewsystem/factory.py`

### 5.1 The problem without a Factory

Imagine that different parts of the application independently create media objects.

Each part would need to determine whether the requested media is a movie, web show, or song.

This can result in repeated conditional logic:

```python
if media_type == "movie":
    media = Movie(...)

elif media_type == "web_show":
    media = WebShow(...)

elif media_type == "song":
    media = Song(...)
```

If more media types are introduced, these conditions may need to be repeated and updated in multiple places.

### 5.2 Actual Factory implementation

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
        raise ValueError(
            "Invalid media type. Choose movie, web_show, or song."
        )
```

### 5.3 Understanding the Factory

The function receives two arguments:

**`media_type`**

Identifies which kind of media object should be created.

**`details`**

A dictionary containing the attributes required by the selected dataclass.

For example:

```python
details = {
    "title": "Interstellar",
    "genre": "Sci-Fi",
    "release_year": 2014,
    "description": "A journey through space.",
    "director": "Christopher Nolan",
    "runtime_minutes": 169
}
```

Calling:

```python
movie = create_media("movie", details)
```

returns a `Movie` object.

### 5.4 Understanding `**details`

The double asterisk operator unpacks a dictionary into keyword arguments.

For example:

```python
details = {
    "title": "Interstellar",
    "genre": "Sci-Fi"
}
```

This:

```python
Movie(**details)
```

is equivalent to:

```python
Movie(
    title="Interstellar",
    genre="Sci-Fi"
)
```

The actual constructor requires all mandatory fields, so the complete dictionary must contain the required attributes.

### 5.5 Why use a Factory?

The Factory provides:

- One central location for media object creation.
- A consistent creation interface.
- Less repeated object-selection logic.
- A clear place to add support for another media type.

### 5.6 Factory responsibilities and limitations

The Factory creates Python objects.

It does not:

- Insert records into SQLite.
- Manage database transactions.
- Perform complete business validation.
- Guarantee that all numeric values are valid.

For example, a `Movie` object can be constructed with a negative runtime because dataclasses do not automatically enforce positivity.

The database and application operations are separate responsibilities.

---

## 6. Media Creation and Database Operations

The actual media creation implementation is in:

`src/mediareviewsystem/operations.py`

The `add_media()` function coordinates object creation and persistence.

There is no separate media service or repository module in the current project.

### 6.1 Overall workflow

The creation process follows these steps:

1. Receive the media type and details.
2. Call the Factory function.
3. Receive the appropriate Python dataclass object.
4. Open a SQLite connection.
5. Insert common attributes into the `media` table.
6. Retrieve the generated `media_id`.
7. Insert type-specific attributes into the correct subtype table.
8. Commit the transaction.
9. Return the generated media ID.

### 6.2 Why insert into the common table first?

The shared `media` table generates the primary key.

The subtype table needs that identifier to establish its foreign-key relationship.

Therefore, the parent record must be inserted first.

For example:

```text
1. Insert Interstellar into media.
2. SQLite generates media_id = 10.
3. Insert media_id = 10 and movie details into movies.
```

The actual ID depends on the existing database records.

### 6.3 Why use one transaction?

Both insertions represent one logical operation.

Consider this situation:

- The common media insertion succeeds.
- The movie subtype insertion fails.

Without rollback, the database could contain an incomplete media record.

The implementation uses one connection for both insertions and commits only after both succeed.

If an exception occurs, the function rolls back the transaction.

This demonstrates the ACID property of **atomicity**.

Atomicity means that a transaction is treated as one logical unit: either all its changes are committed, or its uncommitted changes are rolled back.

### 6.4 Why retrieve `lastrowid`?

SQLite generates the primary key when a new media record is inserted.

The application retrieves it using:

```python
cursor.lastrowid
```

The value is then used when inserting the subtype record.

This avoids manually assigning IDs and ensures that the child record references the newly inserted parent.

---

## 7. Media Retrieval Operations

The current implementation provides several functions in `operations.py`.

### 7.1 `get_media(media_id)`

Retrieves the common media record and its corresponding subtype record.

The function returns a tuple containing:

- The common media row.
- The subtype row.

If the media ID does not exist, it returns `None`.

### 7.2 `list_media()`

Retrieves the available media records from the common media table.

This allows the CLI to display the media catalog.

### 7.3 `search_media(title)`

Searches for media using its title.

The search operation allows the user to find matching titles without retrieving every media record manually.

### 7.4 Why return tuples?

SQLite's `fetchone()` and `fetchall()` return row data.

The current implementation uses these returned rows directly rather than converting every result into a separate domain object.

This keeps the read operations straightforward.

A future version could introduce dedicated response objects if the application becomes more complex.

---

## 8. Database Constraints and Validation

Validation can happen at different levels.

It is important to distinguish between what the current implementation enforces and what it does not.

### 8.1 Database-level constraints

The shared `media` table restricts `media_type` to the three supported values.

Foreign keys maintain relationships between the shared and subtype tables.

Subtype primary keys prevent duplicate subtype rows for the same media ID within an individual subtype table.

### 8.2 Current validation limitations

The current implementation does not define database CHECK constraints enforcing:

- Positive movie runtime.
- Positive web-show seasons.
- Positive web-show episode count.
- Positive song duration.
- A maximum release year.

The Factory also does not perform these validations.

Dataclass type annotations do not provide runtime validation either.

Consequently, additional validation could be introduced before persistence to reject invalid values with clearer messages.

### 8.3 Why validate at more than one level?

Application-level validation can provide understandable feedback before a database operation is attempted.

Database constraints protect data integrity even when a record is inserted through another code path.

The two approaches complement one another.

The current implementation has some database constraints, but does not yet provide comprehensive media-field validation.

---

## 9. Indexes and Query Performance

An index is a database structure that can help SQLite locate records without scanning every row.

For example, an index on `title` may help a query that searches by title.

However, indexes have costs:

- They consume additional storage.
- Inserts and updates require index maintenance.
- They add complexity to database design.

The current media implementation should not be described as having a particular index strategy unless those indexes are actually defined in the database initialization code.

### 9.1 EXPLAIN QUERY PLAN

SQLite provides:

```sql
EXPLAIN QUERY PLAN
SELECT *
FROM media
WHERE title = 'Interstellar';
```

This helps inspect how SQLite plans to execute a query.

It can reveal whether SQLite is using an index or performing a table scan.

Indexes should be introduced based on actual query patterns and measured performance rather than added without a reason.

---

## 10. Design Trade-offs

### 10.1 Shared table plus subtype tables

**Advantages**

- Common attributes are stored in one place.
- Type-specific attributes remain separate.
- The design avoids many irrelevant nullable columns.
- Foreign keys connect common and specialized information.

**Disadvantages**

- Retrieving complete media details may require multiple queries or joins.
- Multiple tables must remain consistent.
- The database does not automatically guarantee exactly one subtype record for every media item.

### 10.2 Dataclasses

**Advantages**

- Provide a clear structure for media objects.
- Reduce repetitive constructor code.
- Support inheritance for shared attributes.
- Improve readability.

**Disadvantages**

- Type annotations do not automatically validate runtime values.
- Additional validation is required for business rules.
- The class structure must be updated when media attributes change.

### 10.3 Factory Pattern

**Advantages**

- Centralizes object creation.
- Separates object creation from database persistence.
- Makes the media creation workflow easier to understand.

**Disadvantages**

- The Factory needs to be updated when new media types are introduced.
- The current implementation uses conditional statements for type selection.
- Missing or unexpected constructor fields can raise `TypeError`.

### 10.4 Direct database operations

**Advantages**

- Fewer modules and less indirection.
- Easy to follow for a small application.
- Transaction handling is visible in the operation itself.

**Disadvantages**

- SQL and application workflow are kept together.
- A larger application may benefit from separating persistence and business logic.
- More complex workflows may require deliberate shared transaction management.

---

## 11. Current Limitations and Future Improvements

| Area | Current state | Possible improvement |
|---|---|---|
| Media creation | Factory plus `add_media()` | Add clearer input validation |
| Subtype consistency | Foreign keys and insertion workflow | Enforce stronger subtype integrity |
| Numeric fields | No positive-value CHECK constraints | Add appropriate validation |
| Media retrieval | Common and subtype rows returned separately | Add joined detail queries |
| Factory | Conditional type selection | Consider a registry if more media types are introduced |
| Database operations | SQL directly in `operations.py` | Consider repository separation if complexity increases |
| Query performance | No verified index strategy documented here | Inspect real query plans before adding indexes |
| Return values | SQLite rows and tuples | Consider dedicated result objects if needed |

These are potential improvements, not claims about existing functionality.

---

## 12. Whiteboard and Interview Defence

Be prepared to explain the following questions.

### Q1. Why did you separate media into multiple tables?

Movies, web shows, and songs share some attributes but have different specialized attributes.

A shared table avoids repeating common information, while subtype tables store fields specific to each category.

### Q2. Why is `media_id` both a primary key and foreign key in the subtype tables?

It uniquely identifies the subtype record and connects it to the corresponding parent media record.

This represents a one-to-one relationship between a parent media record and a record in a particular subtype table.

### Q3. What does ON DELETE CASCADE do?

It automatically deletes dependent subtype records when their parent media record is deleted, provided foreign-key enforcement is enabled.

### Q4. What is the Factory Pattern?

The Factory Pattern centralizes object creation.

In our project, it determines whether to create a `Movie`, `WebShow`, or `Song` object based on the supplied media type.

### Q5. Why does the Factory create an object instead of inserting it into SQLite?

Object creation and database persistence are different responsibilities.

The Factory determines which Python object to construct. The operations module handles storing that object in the database.

### Q6. Why use dataclasses?

Dataclasses reduce repetitive constructor code and provide a clear representation of structured data.

They also work naturally with inheritance.

### Q7. Why insert into `media` before inserting into a subtype table?

The shared table generates the primary key.

The subtype table needs that ID to establish its foreign-key relationship.

### Q8. Why must both insertions share a transaction?

Both insertions represent one logical media-creation operation.

If the subtype insertion fails, the parent insertion should also be rolled back.

### Q9. Does a dataclass validate the type of every value?

No. Type annotations describe the expected values but do not automatically enforce runtime validation.

### Q10. What happens if an unsupported media type is passed to the Factory?

The Factory raises a `ValueError`.

### Q11. Does the Factory communicate with SQLite?

No. It only creates Python objects.

### Q12. How would you retrieve complete movie details?

Retrieve the common media attributes from `media` and the movie-specific attributes from `movies`, using their shared `media_id`.

A JOIN can combine these rows into one query.

### Q13. What is the difference between a foreign key and a CHECK constraint?

A foreign key maintains a relationship between tables.

A CHECK constraint restricts the values that a column or row may contain.

### Q14. Why not store all media types in one large table?

A single wide table would contain many attributes that are irrelevant to particular media types, resulting in unnecessary nullable columns.

Separate subtype tables provide a clearer representation of the data.

---

## 13. Completion Checklist

- [x] Shared media table.
- [x] Movie subtype table.
- [x] Web-show subtype table.
- [x] Song subtype table.
- [x] Foreign-key relationships.
- [x] Cascading delete relationships.
- [x] Base Media dataclass.
- [x] Movie dataclass.
- [x] WebShow dataclass.
- [x] Song dataclass.
- [x] Factory function.
- [x] Media creation operation.
- [x] Common media retrieval.
- [x] Media listing.
- [x] Title search.
- [x] Transaction handling for related media insertions.
- [x] Automated media tests.

### Future improvements

- [ ] More comprehensive media input validation.
- [ ] Stronger subtype consistency enforcement.
- [ ] Positive-value constraints for numeric subtype fields.
- [ ] Joined queries for complete media details.
- [ ] Query-plan and index evaluation.
- [ ] Additional whiteboard practice.

**Implementation status:** The media catalog, dataclass models, Factory Pattern, database insertion workflow, and basic retrieval operations are implemented and covered by the project's automated tests.