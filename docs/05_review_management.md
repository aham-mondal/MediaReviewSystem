# Review Management

## 1. Introduction

The review management module allows users to submit ratings and comments for movies, web shows and songs.

A review connects two entities:

- A user who submits the review.
- A media item being reviewed.

For example:

| User | Media | Rating | Review |
|---|---|---:|---|
| Alice | Interstellar | 5 | Excellent movie |
| Bob | Interstellar | 4 | A very good movie |
| Alice | Breaking Bad | 5 | Great series |

The application stores these records in the `reviews` table.

The review management functionality includes:

1. Adding a review.
2. Preventing duplicate reviews by the same user for the same media.
3. Retrieving reviews for a media item.
4. Updating an existing review.
5. Calculating average ratings.
6. Invalidating cached review data when reviews change.

The main implementation is in:

`src/mediareviewsystem/operations.py`

---

## 2. Functional Requirements and Business Rules

Before implementing a feature, it is important to define what the application should allow.

### 2.1 Functional Requirements

The review functionality should allow a user to:

- Submit a rating for a media item.
- Optionally provide a written comment.
- View reviews submitted for a media item.
- Update their existing review.
- View aggregate rating information through the top-rated media operation.

### 2.2 Business Rules

The current implementation follows these important rules:

| Rule | Explanation |
|---|---|
| User must exist | A review references an existing user |
| Media must exist | A review references an existing media item |
| Rating range | Rating must be between 1 and 5 |
| One review per user per media | A user cannot create multiple reviews for the same media item |
| Review text is optional | A review can contain only a rating |
| Reviews can be updated | An existing review can have its rating and comment changed |
| Cache must be invalidated | Adding or updating a review clears the cached reviews for that media |

These rules are enforced through a combination of SQLite constraints and application operations.

### 2.3 What Is Not Implemented?

The following are not current features:

- Deleting individual reviews through a CLI command.
- Review moderation.
- Review history.
- Review likes or helpful votes.
- User authentication.
- A separate review service or repository module.

They may be considered future enhancements.

---

## 3. Database Design

### 3.1 Why Do We Need a Separate Reviews Table?

A user can review multiple media items.

A media item can receive reviews from multiple users.

This creates a many-to-many relationship between users and media.

The relationship also contains additional information:

- Rating.
- Review text.
- Review timestamp, where defined in the database schema.

Therefore, we use a separate junction table named `reviews`.

Conceptually:

```text
USERS                  MEDIA
+---------+            +---------+
| user_id |            | media_id|
| username|            | title   |
+---------+            +---------+
     |                      |
     |                      |
     +----------+-----------+
                |
                v
             REVIEWS
         +--------------+
         | review_id    |
         | user_id      |
         | media_id     |
         | rating       |
         | review_text  |
         +--------------+
```

### 3.2 Reviews Table

The table contains the following important fields:

| Column | Purpose |
|---|---|
| `review_id` | Unique identifier for a review |
| `user_id` | User who submitted the review |
| `media_id` | Media item being reviewed |
| `rating` | Numerical rating |
| `review_text` | Optional written comment |

The table also uses database constraints to protect data integrity.

The authoritative schema is the `CREATE TABLE reviews` statement in `database.py`.

Conceptually, the table has this structure:

```sql
CREATE TABLE IF NOT EXISTS reviews (
    review_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    media_id INTEGER NOT NULL,
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    review_text TEXT DEFAULT '',
    UNIQUE (user_id, media_id),
    FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,
    FOREIGN KEY (media_id)
        REFERENCES media(media_id)
        ON DELETE CASCADE
);
```

The exact table definition in `database.py` is the source of truth if the schema is changed later.

### 3.3 Understanding the Primary Key

```sql
review_id INTEGER PRIMARY KEY AUTOINCREMENT
```

The primary key uniquely identifies each review record.

For example:

| review_id | user_id | media_id | rating |
|---:|---:|---:|---:|
| 1 | 1 | 1 | 5 |
| 2 | 3 | 1 | 4 |
| 3 | 1 | 2 | 5 |

Even when multiple users review the same media item, each review has a different `review_id`.

### 3.4 Why Is `(user_id, media_id)` Unique?

Consider this situation:

Alice submits a review for Interstellar.

The application should not allow Alice to submit another independent review for the same movie.

The following constraint prevents that:

```sql
UNIQUE (user_id, media_id)
```

It means that the combination of user ID and media ID must be unique.

It does not mean that either column must be unique individually.

For example:

| user_id | media_id | Allowed? |
|---:|---:|---|
| 1 | 1 | Yes |
| 2 | 1 | Yes |
| 1 | 2 | Yes |
| 1 | 1 | No |

Different users can review the same media, and the same user can review different media.

Only the duplicate combination is rejected.

### 3.5 Why Use Foreign Keys?

A review should not reference a user or media item that does not exist.

The foreign keys establish these relationships:

```sql
FOREIGN KEY (user_id) REFERENCES users(user_id)
```

```sql
FOREIGN KEY (media_id) REFERENCES media(media_id)
```

Foreign keys protect referential integrity.

If a referenced user or media record is deleted, `ON DELETE CASCADE` allows its dependent review records to be deleted automatically.

Remember that SQLite foreign-key enforcement must be enabled for each connection. Our `get_connection()` function does this.

### 3.6 Why Use a Rating CHECK Constraint?

A rating should be between 1 and 5.

The database constraint is:

```sql
CHECK (rating BETWEEN 1 AND 5)
```

This prevents values such as:

- 0
- -1
- 6
- 10

The constraint protects the database even if an insertion is attempted outside the normal CLI workflow.

### 3.7 Indexing

An index helps a database find records without scanning an entire table.

For example, an index on `media_id` could help retrieve reviews for a particular media item.

However, the current project does not explicitly define a separate review index.

The unique constraint on `(user_id, media_id)` creates an index in SQLite to enforce uniqueness. That index can also help queries that use the leading `user_id` column.

We should not claim that a dedicated `media_id` index exists unless one is explicitly added to the schema.

---

## 4. Review Model

### File: `src/mediareviewsystem/models.py`

The project defines a `Review` dataclass.

```python
from dataclasses import dataclass

@dataclass
class Review:
    user_id: int
    media_id: int
    rating: int
    review_text: str = ""
```

### 4.1 Why Use a Dataclass?

A dataclass provides a convenient way to represent structured data.

Without a dataclass, we would need to write an initializer manually:

```python
class Review:
    def __init__(self, user_id, media_id, rating, review_text=""):
        self.user_id = user_id
        self.media_id = media_id
        self.rating = rating
        self.review_text = review_text
```

Using `@dataclass` avoids this repetitive code.

### 4.2 Understanding the Default Value

```python
review_text: str = ""
```

This means the review comment is optional.

If the caller does not provide a comment, it defaults to an empty string.

For example:

```python
review = Review(
    user_id=1,
    media_id=1,
    rating=5
)
```

The resulting object has:

```text
user_id = 1
media_id = 1
rating = 5
review_text = ""
```

### 4.3 Why Does the Model Not Validate Everything?

A dataclass mainly defines the structure of an object.

It does not automatically enforce all business rules.

For example:

```python
review = Review(1, 1, 10)
```

Python can create this object even though a rating of 10 is invalid for our application.

The database CHECK constraint protects stored data. Application-level validation can provide earlier and clearer feedback.

The distinction is:

- Model: describes the data.
- Application logic: coordinates operations and business rules.
- Database constraints: protect persistent data integrity.

---

## 5. Review Operations

All current review operations are implemented in `operations.py`.

There is no separate `review_repository.py` or `review_service.py`.

The module contains the SQL and coordinates database and cache operations.

### 5.1 Adding a Review

Function:

```python
add_review(user_id, media_id, rating, review_text="")
```

Its responsibilities are:

1. Open a database connection.
2. Insert the review.
3. Commit the transaction.
4. Invalidate the cached reviews for the media item.
5. Return the inserted review ID.
6. Close the database connection.

The insertion uses parameterized SQL.

Conceptually:

```sql
INSERT INTO reviews (
    user_id,
    media_id,
    rating,
    review_text
)
VALUES (?, ?, ?, ?);
```

The values are supplied separately:

```python
(user_id, media_id, rating, review_text)
```

The `?` placeholders are SQLite parameter placeholders.

They should not be replaced with string concatenation.

### 5.2 Retrieving Reviews for a Media Item

Function:

```python
get_media_reviews(media_id)
```

This operation retrieves the reviews associated with a particular media item.

It first checks Redis.

If a cached result exists, it converts the JSON data back into Python data and returns it.

If no cached result exists:

1. It queries SQLite.
2. It retrieves the review information.
3. It stores the result in Redis.
4. It returns the result.

This avoids repeatedly querying SQLite for the same review list.

### 5.3 Updating a Review

Function:

```python
update_review(user_id, media_id, rating, review_text="")
```

The operation updates the review associated with the supplied user and media IDs.

Conceptually:

```sql
UPDATE reviews
SET rating = ?,
    review_text = ?
WHERE user_id = ?
AND media_id = ?;
```

The update uses both IDs to identify the review.

The function commits the update and checks the affected row count.

If a row was updated, it invalidates the corresponding Redis cache key.

The function returns the row count.

For example:

- `1` means one row was updated.
- `0` means no matching review was found.

### 5.4 Why Update Instead of Insert Again?

The database allows only one review for a given `(user_id, media_id)` pair.

If a user wants to change their rating, the existing record should be updated.

This preserves the one-review-per-user-per-media rule.

### 5.5 Review Deletion

The current project does not expose a function or CLI command for deleting an individual review.

This is intentionally distinguished from database-level cascading deletion.

If a referenced user or media item is deleted, the configured foreign-key cascade can remove dependent reviews.

That does not mean the application currently implements a user-facing review deletion feature.

---

## 6. Submitting a Review: Complete Workflow

Suppose Alice wants to review Interstellar.

Assume:

- Alice has user ID 1.
- Interstellar has media ID 1.
- Her rating is 5.
- Her comment is "Excellent movie".

The CLI command is:

```powershell
uv run python .\media_review.py --review 1 5 "Excellent movie" --user-id 1
```

### 6.1 Execution Flow

```text
User executes CLI command
          |
          v
argparse reads arguments
          |
          v
CLI calls operations.add_review()
          |
          v
Open SQLite connection
          |
          v
Execute parameterized INSERT
          |
          v
SQLite checks constraints
          |
          v
Commit transaction
          |
          v
Clear Redis reviews:<media_id>
          |
          v
Return review ID
          |
          v
CLI displays result
```

### 6.2 Why Are User and Media IDs Important?

A review references both entities.

The database foreign keys ensure that the supplied IDs correspond to existing records.

If the user does not exist, the insert fails.

If the media item does not exist, the insert also fails.

This prevents orphan review records.

### 6.3 Why Is Duplicate Review Prevention Necessary?

Imagine the application checks whether a review already exists before inserting.

Two requests could theoretically perform the check before either one inserts.

Both might conclude that no review exists.

This is a race condition.

The unique database constraint is the final protection.

Even if application-level checking is added in the future, the database constraint should remain.

### 6.4 Handling Database Errors

SQLite can raise database exceptions when an operation violates a constraint.

Examples include:

- Foreign-key violation.
- Duplicate user/media review.
- Invalid rating.
- Other database-level errors.

The application currently relies on SQLite constraints and the exception handling in its operations.

It does not use a custom review exception hierarchy.

---

## 7. Viewing Reviews

### 7.1 CLI Command

To retrieve reviews for media item 1:

```powershell
uv run python .\media_review.py --reviews 1
```

The CLI calls:

```python
operations.get_media_reviews(1)
```

### 7.2 What Information Is Returned?

The review retrieval operation provides review information associated with the selected media item, including reviewer identity, rating and review text.

An illustrative result could look like:

```text
('alice', 5, 'Excellent movie')
('bob', 4, 'A very good movie')
```

The exact output depends on the current database records.

### 7.3 Empty Results

If a media item has no reviews, the operation should return an empty result rather than inventing a review.

The CLI can then display an appropriate message.

### 7.4 Why Retrieve Reviews by Media ID?

A media ID identifies one particular media record.

It is a useful lookup key because titles are not guaranteed to be unique.

For example, our existing database contains more than one media record with the title `Interstellar`.

Using the media ID avoids ambiguity.

---

## 8. Updating Reviews

### 8.1 CLI Command

Example:

```powershell
uv run python .\media_review.py --update-review 1 3 "Updated my rating" --user-id 1
```

This requests an update to the review submitted by user 1 for media item 1.

The CLI calls:

```python
operations.update_review(
    user_id,
    media_id,
    rating,
    review_text
)
```

### 8.2 Why Include Both IDs in the UPDATE?

The query identifies a review using:

```sql
WHERE user_id = ?
AND media_id = ?
```

This identifies the review belonging to the supplied user for the supplied media item.

It is more appropriate than updating a review using only a media ID, because multiple users can review the same media.

### 8.3 What Does Row Count Mean?

SQLite's cursor provides a `rowcount` value.

The application returns this value.

For example:

```python
if cursor.rowcount > 0:
    clear_cached_reviews(media_id)
```

If a matching review was updated, the cache is invalidated.

If no review matched the supplied user and media IDs, the row count is zero.

### 8.4 Current Limitation: Authentication

The CLI accepts a user ID supplied by the caller.

This is not authentication.

A production application must verify the identity of the logged-in user before allowing review updates.

The current project demonstrates review ownership through the user/media pair, but it does not implement a secure login system.

---

## 9. Transactions and Connection Management

A transaction is a group of database operations treated as one logical unit.

The review insertion is a database transaction.

### 9.1 Commit

After a successful insertion:

```python
connection.commit()
```

The commit makes the transaction's changes persistent.

### 9.2 Rollback

If a database operation fails before commit, the application should roll back the transaction:

```python
connection.rollback()
```

This prevents a failed operation from leaving partially applied changes.

### 9.3 Connection Closure

The operation closes its database connection when finished.

The project's `get_connection()` function returns a normal SQLite connection. It is not a custom context manager.

The operation itself is responsible for managing the connection lifecycle.

### 9.4 Why Are Transactions Important?

Consider a review insertion that fails because the user ID is invalid.

The application should not report a successful review.

Transactions allow the application to distinguish between successful and failed database changes.

### 9.5 SQLite and Concurrent Reviews

The project includes a test that submits reviews using multiple worker threads.

Each operation obtains its own SQLite connection.

SQLite supports multiple readers, but it serializes database writes.

This means multiple workers can execute tasks concurrently, but they do not all modify the SQLite database at precisely the same time.

The database constraints still protect the stored data.

---

## 10. Redis Cache Integration

The review retrieval operation uses Redis to avoid repeatedly querying SQLite.

### 10.1 Why Cache Reviews?

Suppose a media item has many reviews and many users repeatedly request them.

Without caching:

```text
Request 1 -> SQLite query
Request 2 -> SQLite query
Request 3 -> SQLite query
Request 4 -> SQLite query
```

With caching:

```text
Request 1 -> SQLite query -> Redis
Request 2 -> Redis
Request 3 -> Redis
Request 4 -> Redis
```

Redis can serve repeated requests without requiring another SQLite query.

### 10.2 Cache Key

The cache key is:

```text
reviews:<media_id>
```

Examples:

```text
reviews:1
reviews:2
reviews:3
```

Each media item has a separate cache entry.

### 10.3 Cache Expiration

The application stores cached review results with a TTL of 300 seconds.

TTL means Time To Live.

After 300 seconds, Redis automatically expires the key.

This prevents old cached values from remaining indefinitely.

### 10.4 Why Use JSON?

Redis stores the cached result as a JSON string.

The application serializes data with:

```python
json.dumps(reviews)
```

It deserializes the data with:

```python
json.loads(cached_reviews)
```

JSON provides a convenient way to represent the review data as a string.

One detail: tuples stored through JSON are converted into JSON arrays and become Python lists when loaded. The application converts the returned rows into tuples before returning cached results.

### 10.5 Cache Invalidation After Insert

When a review is added, the cached result for that media item is no longer complete.

Therefore:

```python
clear_cached_reviews(media_id)
```

is called after the database commit.

### 10.6 Cache Invalidation After Update

When a review is updated, the cached result may contain the old rating or comment.

The application clears the cache after a successful update.

### 10.7 Why Commit Before Invalidating?

The database is the source of truth.

The correct sequence is:

1. Update SQLite.
2. Commit the transaction.
3. Invalidate the Redis key.

If the cache were cleared before the database transaction succeeded, the next request might reload unchanged data.

### 10.8 What Happens if Redis Is Unavailable?

The cache module catches Redis errors.

If Redis is unavailable:

- Review retrieval falls back to SQLite.
- The application prints a warning.
- The application continues to return review data.
- Cache storage or invalidation may be skipped.

This makes Redis an optional performance component rather than a requirement for basic review retrieval.

---

## 11. Important SQL Concepts

### 11.1 INSERT

The INSERT statement creates a new review record.

```sql
INSERT INTO reviews (
    user_id,
    media_id,
    rating,
    review_text
)
VALUES (?, ?, ?, ?);
```

### 11.2 UPDATE

The UPDATE statement changes an existing record.

```sql
UPDATE reviews
SET rating = ?,
    review_text = ?
WHERE user_id = ?
AND media_id = ?;
```

Without a WHERE clause, every row in the table could be updated.

### 11.3 SELECT

The SELECT statement retrieves review data.

```sql
SELECT *
FROM reviews
WHERE media_id = ?;
```

This returns reviews associated with one media item.

### 11.4 JOIN

A JOIN combines information from related tables.

For example, a review contains a user ID, but the username is stored in the users table.

A join can retrieve both:

```sql
SELECT
    users.username,
    reviews.rating,
    reviews.review_text
FROM reviews
JOIN users
    ON reviews.user_id = users.user_id
WHERE reviews.media_id = ?;
```

### 11.5 Aggregate Functions

An aggregate function calculates a value from multiple rows.

The project uses `AVG()` to calculate average ratings.

```sql
SELECT AVG(rating)
FROM reviews
WHERE media_id = ?;
```

Other useful aggregate functions include:

| Function | Purpose |
|---|---|
| `COUNT()` | Counts rows |
| `SUM()` | Adds values |
| `AVG()` | Calculates an average |
| `MIN()` | Finds the minimum |
| `MAX()` | Finds the maximum |

### 11.6 GROUP BY

The top-rated media operation groups reviews by media item.

Conceptually:

```sql
SELECT
    media.title,
    ROUND(AVG(reviews.rating), 2)
FROM media
JOIN reviews
    ON media.media_id = reviews.media_id
GROUP BY media.media_id
ORDER BY AVG(reviews.rating) DESC;
```

The result contains one average rating per media record that has reviews.

### 11.7 Why Group by Media ID?

Titles may not be unique.

Grouping by `media_id` ensures that separate media records are not accidentally merged just because they share a title.

### 11.8 ORDER BY

The query uses:

```sql
ORDER BY AVG(reviews.rating) DESC;
```

`DESC` sorts from highest to lowest.

Using `ASC` would sort from lowest to highest.

### 11.9 Parameterized Queries

The application uses placeholders:

```python
connection.execute(
    "SELECT * FROM reviews WHERE media_id = ?",
    (media_id,)
)
```

The values are passed separately from the SQL statement.

This helps prevent SQL injection and ensures that values are handled as parameters rather than SQL code.

---

## 12. Security Considerations

### 12.1 SQL Injection

SQL injection occurs when untrusted input is incorporated into an SQL statement in an unsafe way.

Unsafe example:

```python
query = (
    "SELECT * FROM reviews WHERE media_id = "
    + str(media_id)
)
```

Safer example:

```python
connection.execute(
    "SELECT * FROM reviews WHERE media_id = ?",
    (media_id,)
)
```

The project uses parameterized SQL for database operations.

### 12.2 Authentication vs Authorization

Authentication answers:

"Who are you?"

Authorization answers:

"What are you allowed to do?"

The current project does not implement authentication.

Accepting a `--user-id` argument does not establish the identity of the caller.

A production system must authenticate users before allowing them to submit or update reviews.

### 12.3 Review Text Is Untrusted Input

Review comments are supplied by users.

They should be treated as untrusted input.

Parameterized SQL protects the database query, but it does not automatically make text safe for every output context.

If review comments are later displayed in a web page, appropriate output escaping will also be necessary.

### 12.4 Rating Validation

A database CHECK constraint restricts ratings to the valid range.

The application should also provide clear feedback for invalid values.

Database constraints remain important because other code or tools could access the database directly.

---

## 13. Testing Strategy

The review functionality is tested using pytest.

The review tests are located in:

`tests/test_reviews.py`

### 13.1 Successful Review Submission

Test:

`test_add_review`

Verifies that a valid review can be added.

### 13.2 Review Without a Comment

Test:

`test_add_review_without_comment`

Verifies that a review can be submitted without supplying a comment.

### 13.3 Duplicate Review Prevention

Test:

`test_duplicate_review_rejected`

Verifies that a user cannot submit a second review for the same media item.

### 13.4 Invalid Rating

The project tests invalid ratings such as:

- 0
- 6
- -1

These values should be rejected.

### 13.5 Missing User

Test:

`test_nonexistent_user_rejected`

Verifies that a review cannot reference a nonexistent user.

### 13.6 Missing Media

Test:

`test_nonexistent_media_rejected`

Verifies that a review cannot reference a nonexistent media item.

### 13.7 Updating a Review

Test:

`test_update_review`

Verifies that an existing review can be updated.

### 13.8 Updating a Nonexistent Review

Test:

`test_update_nonexistent_review`

Verifies that an update with no matching user/media review does not report a successful update.

### 13.9 Top-Rated Media

Test:

`test_get_top_rated_media`

Verifies the aggregate rating operation.

### 13.10 Concurrent Review Submissions

Test:

`test_concurrent_review_submissions`

Verifies that multiple worker tasks can submit reviews for the same media item using separate connections.

The test checks that the expected reviews are stored.

It does not prove that SQLite performs simultaneous writes. SQLite serializes writes internally.

### 13.11 Test Isolation

The tests use a temporary database rather than the real project database.

Redis operations are also replaced with test-safe functions in the fixture so tests do not alter production cache entries.

This keeps tests independent from the real project data.

### 13.12 Run the Tests

From the project root:

```powershell
uv run pytest -v
```

The latest verified full project test run contained 27 passing tests.

---

## 14. Important Design Decisions

### 14.1 One Review Per User Per Media

A unique constraint on `(user_id, media_id)` prevents duplicate reviews.

This is more reliable than depending only on an application-level check.

### 14.2 Use a Separate Reviews Table

Reviews represent a many-to-many relationship between users and media and contain their own attributes.

A separate table is therefore appropriate.

### 14.3 Use SQLite as the Source of Truth

Redis is only a cache.

The persistent review records are stored in SQLite.

If Redis is unavailable, the application can still retrieve reviews from SQLite.

### 14.4 Invalidate Cache After Changes

Review insertions and updates invalidate the corresponding media review cache.

This prevents the application from intentionally continuing to serve stale cached review data after a successful change.

### 14.5 Keep Review Operations Together

Review-related functions are currently in `operations.py`.

A separate repository or service layer could be introduced later if the project becomes larger.

It is not part of the current implementation.

### 14.6 No Individual Review Deletion

The current application does not expose individual review deletion.

This keeps the implemented scope focused on adding, viewing and updating reviews.

---

## 15. Future Enhancements

These features are possible extensions, not current functionality.

### 15.1 Review Pagination

If a media item receives thousands of reviews, returning all reviews at once may be inefficient.

Pagination retrieves a limited number of records at a time.

Example:

```sql
SELECT *
FROM reviews
WHERE media_id = ?
LIMIT 10 OFFSET 0;
```

The next page could use:

```sql
SELECT *
FROM reviews
WHERE media_id = ?
LIMIT 10 OFFSET 10;
```

### 15.2 Rating Distribution

A rating distribution shows how many users selected each rating.

Example:

| Rating | Number of reviews |
|---:|---:|
| 1 | 2 |
| 2 | 3 |
| 3 | 5 |
| 4 | 12 |
| 5 | 20 |

A query could use:

```sql
SELECT rating, COUNT(*)
FROM reviews
WHERE media_id = ?
GROUP BY rating
ORDER BY rating;
```

### 15.3 Review Moderation

A moderation system could allow administrators to review inappropriate content.

Possible additions include:

- Review status.
- Reported review flag.
- Moderator ID.
- Moderation timestamp.

### 15.4 Review History

Instead of overwriting an old review, the application could preserve previous versions.

This would require a separate review-history table.

### 15.5 Helpful Votes

Users could mark reviews as helpful.

A separate table could record which users found which reviews helpful.

A unique constraint could prevent the same user from voting multiple times on the same review.

### 15.6 Authentication

A login system could identify the actual user instead of trusting a manually supplied user ID.

This would be essential before exposing review modification to multiple real users.

### 15.7 Review Deletion

An explicit deletion operation could allow users to remove their own reviews.

It should verify the user's identity and ownership before deleting a record.

---

## 16. Whiteboard and Interview Preparation

### Q1. Why do we need a separate reviews table?

Because users and media have a many-to-many relationship. A separate table stores the relationship and additional attributes such as rating and review text.

### Q2. Why is `(user_id, media_id)` unique?

It enforces one review per user for each media item while allowing different users to review the same media.

### Q3. Why use a primary key if the pair is already unique?

The `review_id` provides a simple unique identifier for each review. The composite unique constraint enforces the business rule independently.

### Q4. Why use foreign keys?

They prevent reviews from referencing nonexistent users or media records and help maintain referential integrity.

### Q5. Why use a CHECK constraint?

It prevents invalid ratings from being stored in the database.

### Q6. Why use parameterized SQL?

It separates SQL statements from supplied values and helps prevent SQL injection.

### Q7. What is the difference between INSERT and UPDATE?

INSERT creates a new record. UPDATE modifies an existing record.

### Q8. Why does the update query use both user ID and media ID?

Because several users may review the same media. Both IDs identify the particular review that belongs to the supplied user.

### Q9. Why use `rowcount`?

It tells the application how many rows were affected by the update. A zero result means no matching record was updated.

### Q10. What is a database transaction?

A transaction is a group of database operations treated as one logical unit. It is committed when successful or rolled back when an error occurs.

### Q11. What happens if two users submit reviews simultaneously?

Each operation uses its own connection. SQLite serializes writes, and the database constraints protect data integrity.

### Q12. What happens if the same user submits the same review twice?

The unique constraint on `(user_id, media_id)` rejects the second insertion.

### Q13. Why use Redis for reviews?

Redis stores frequently requested review results temporarily so repeated requests can avoid querying SQLite.

### Q14. What is cache invalidation?

It is the process of removing or updating cached information when the underlying data changes.

### Q15. Why invalidate the cache after an update?

The cached review may contain the old rating or comment. Removing the key ensures that the next retrieval can load updated data from SQLite.

### Q16. Why commit before invalidating the cache?

The database is the source of truth. Committing first ensures that a subsequent cache refill reads committed data.

### Q17. What happens when Redis is unavailable?

The application can retrieve reviews directly from SQLite. Caching is skipped, and a warning is displayed.

### Q18. What is the difference between authentication and authorization?

Authentication verifies identity. Authorization determines what an identified user is permitted to do.

### Q19. Does the current CLI implement secure review ownership?

No. It accepts a supplied user ID, but does not authenticate the caller. A production implementation would need an authentication mechanism.

### Q20. Why not store the average rating directly in the media table?

The average is derived from review records. Calculating it from the source reviews avoids maintaining a duplicated value that could become inconsistent.

### Q21. Why group by media ID instead of title?

Titles are not guaranteed to be unique. Grouping by media ID keeps different media records separate.

### Q22. Does the application support deleting individual reviews?

No. The current implementation supports insertion, retrieval and updating. Individual review deletion is a possible future enhancement.

### Q23. Why is a separate review repository not used?

The project uses a simplified architecture. Review SQL and application operations are kept together in `operations.py`. A repository could be introduced if the application grows.

### Q24. What is the role of the Review dataclass?

It represents review information as a structured Python object. It does not replace database constraints or provide complete business validation.

---

## 17. Whiteboard Exercise

Design a review-management system for a media platform.

### Requirements

1. A user can review multiple media items.
2. A media item can receive reviews from multiple users.
3. Each user can submit only one review per media item.
4. Ratings must be between 1 and 5.
5. Reviews contain optional comments.
6. Users can update their reviews.
7. Review retrieval should support caching.

### Step 1: Identify the Entities

- Users
- Media
- Reviews

### Step 2: Identify Relationships

A user has many reviews.

A media item has many reviews.

Each review belongs to one user and one media item.

### Step 3: Define Constraints

- Primary key on `review_id`.
- Foreign key on `user_id`.
- Foreign key on `media_id`.
- Unique constraint on `(user_id, media_id)`.
- CHECK constraint on rating.

### Step 4: Design the Insert Query

```sql
INSERT INTO reviews (
    user_id,
    media_id,
    rating,
    review_text
)
VALUES (?, ?, ?, ?);
```

### Step 5: Design the Update Query

```sql
UPDATE reviews
SET rating = ?,
    review_text = ?
WHERE user_id = ?
AND media_id = ?;
```

### Step 6: Explain Cache Invalidation

After a successful insert or update:

1. Commit the SQLite transaction.
2. Delete the Redis key for that media item.
3. Fetch fresh data from SQLite when reviews are next requested.
4. Store the new result in Redis.

### Step 7: Explain Failure Cases

Consider:

- Nonexistent user.
- Nonexistent media.
- Duplicate review.
- Invalid rating.
- Redis unavailable.
- Database operation failure.

The database constraints and transaction handling protect persistent data. Redis failure should not prevent basic review retrieval.

---

## 18. Final Summary

The review management functionality is responsible for handling user ratings and comments.

The implementation uses:

- A separate `reviews` table.
- Primary and foreign keys.
- A unique `(user_id, media_id)` constraint.
- A rating CHECK constraint.
- A Python `Review` dataclass.
- Parameterized SQL statements.
- SQLite transactions.
- Redis caching.
- Cache invalidation after review changes.
- Pytest tests for review behaviour.

The main review functions are implemented in `operations.py`.

The current implementation supports adding, retrieving and updating reviews. It does not implement individual review deletion, authentication, moderation or review history.

The key design principle is that **SQLite remains the source of truth, while Redis is an optional performance optimization.**