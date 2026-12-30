# Database and User Management

## 1. Scope

This document explains the SQLite database foundation and user-management functionality of the Media Review and Recommendation System.

It covers:

- Database location and connection management.
- SQLite connection and transaction lifecycle.
- User table structure and constraints.
- User registration and retrieval.
- Parameterized SQL queries.
- Error handling and database reliability.
- Current implementation limitations and possible improvements.

The explanations distinguish between the implementation currently present in the project and alternative approaches that could be introduced in the future.

---

## 2. Database Location

The database configuration is defined in:

`src/mediareviewsystem/database.py`

The project uses the following configuration:

```python
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "data" / "media_reviews.db"
```

### 2.1 Understanding the database path

The `Path` class from Python's `pathlib` module provides an object-oriented way to work with filesystem paths.

- `__file__` represents the location of the current Python file.
- `.resolve()` converts the path into an absolute path.
- `.parents[2]` moves two directory levels upward from the current file's directory.

For our project structure:

```text
MediaReviewSystem/
|
|-- src/
|   |-- mediareviewsystem/
|       |-- database.py
|
|-- data/
|   |-- media_reviews.db
```

The database is stored inside the project's `data` directory.

### 2.2 Why derive the path from `__file__`?

Using a path relative to the source file makes database location independent of the directory from which the application is launched.

For example, the application can be executed from the project root or another working directory without changing the database path.

The `get_connection()` function also creates the parent directory if it does not already exist:

```python
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
```

- `parents=True` allows missing parent directories to be created.
- `exist_ok=True` prevents an error if the directory already exists.

---

## 3. SQLite Connection and Transaction Lifecycle

The application centralizes the creation of SQLite connections in the `get_connection()` function.

However, this function is not a context manager. It simply creates and returns a database connection.

### 3.1 Actual implementation

```python
def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")

    return connection
```

### 3.2 Understanding the implementation

**Step 1: Create the database directory**

```python
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
```

Ensures that the directory containing the database exists.

**Step 2: Establish the connection**

```python
connection = sqlite3.connect(DB_PATH)
```

Creates a connection to the SQLite database.

If the database file does not exist, SQLite can create it.

**Step 3: Enable foreign-key enforcement**

```python
connection.execute("PRAGMA foreign_keys = ON")
```

SQLite foreign-key enforcement must be enabled separately for each connection.

This statement ensures that foreign-key constraints are enforced for operations performed through this connection.

**Step 4: Return the connection**

```python
return connection
```

The calling function receives the connection and is responsible for using and closing it.

### 3.3 Connection lifecycle in our application

The database operations generally follow this pattern:

```python
connection = get_connection()

try:
    # Execute database operations.
    connection.commit()

finally:
    connection.close()
```

For operations involving multiple related writes, such as `add_media()`, the implementation also handles rollback:

```python
connection = get_connection()

try:
    # Execute related database operations.
    connection.commit()

except Exception:
    connection.rollback()
    raise

finally:
    connection.close()
```

The lifecycle is:

1. Obtain a database connection.
2. Execute SQL statements.
3. Commit successful changes.
4. Roll back changes if an exception occurs in operations that implement explicit rollback handling.
5. Close the connection in the `finally` block.

### 3.4 Why use `finally`?

The `finally` block executes whether the `try` block completes successfully or an exception occurs.

This makes it useful for resource cleanup.

Database connections should be closed after use to release resources and avoid leaving unnecessary open connections.

### 3.5 Important distinction: connection versus transaction

A database connection represents the communication between Python and SQLite.

A transaction represents a group of database operations treated as one logical unit.

The connection does not automatically commit every operation merely because `get_connection()` returns it.

The calling function decides when to commit or roll back.

---

## 4. User Table Design

The `users` table is created by `initialize_database()` in `database.py`.

### 4.1 Actual SQL schema

```sql
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE
);
```

### 4.2 Column explanation

| Column | Data type | Purpose |
|---|---|---|
| `user_id` | INTEGER | Unique identifier for each user |
| `username` | TEXT | Username of the registered user |
| `email` | TEXT | Email address of the user |

### 4.3 Understanding the constraints

**PRIMARY KEY**

```sql
user_id INTEGER PRIMARY KEY
```

A primary key uniquely identifies every record in a table.

SQLite automatically assigns an integer identifier when one is not explicitly supplied.

**NOT NULL**

```sql
username TEXT NOT NULL
```

Prevents the username column from containing SQL `NULL`.

**UNIQUE**

```sql
username TEXT NOT NULL UNIQUE,
email TEXT NOT NULL UNIQUE
```

Prevents duplicate usernames and duplicate email values.

For example, attempting to register another user with an existing username causes a uniqueness constraint violation.

The current schema does not explicitly specify `COLLATE NOCASE`, so it does not declare case-insensitive uniqueness.

### 4.4 Why enforce uniqueness in the database?

Consider two registration requests arriving close together.

Both requests might check whether a username exists before either inserts it.

Without a database-level uniqueness constraint, both could potentially insert the same username.

The database constraint provides the final protection against duplicate values.

The current application relies on these database constraints rather than performing a separate preliminary duplicate check.

---

## 5. User Management Implementation

User-management operations are implemented directly in:

`src/mediareviewsystem/operations.py`

The project does not currently have separate user repository or user service modules.

Two functions handle the user-related database operations:

- `add_user()`
- `get_user()`

### 5.1 User registration: `add_user()`

Actual implementation:

```python
def add_user(username, email):
    connection = get_connection()

    try:
        cursor = connection.execute(
            "INSERT INTO users (username, email) VALUES (?, ?)",
            (username, email)
        )
        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()
```

### 5.2 Step-by-step explanation

**Step 1: Obtain a connection**

```python
connection = get_connection()
```

Opens a connection to the SQLite database.

**Step 2: Execute the INSERT statement**

```python
cursor = connection.execute(
    "INSERT INTO users (username, email) VALUES (?, ?)",
    (username, email)
)
```

Inserts the supplied username and email into the users table.

**Step 3: Commit the transaction**

```python
connection.commit()
```

Makes the inserted record permanent in the database.

**Step 4: Return the generated identifier**

```python
return cursor.lastrowid
```

`lastrowid` returns the row ID generated by the most recent INSERT operation performed through that connection.

The application uses this value to identify the newly registered user.

**Step 5: Close the connection**

```python
finally:
    connection.close()
```

Closes the connection after the operation.

### 5.3 Parameterized SQL queries

The registration function uses:

```sql
INSERT INTO users (username, email) VALUES (?, ?)
```

The question marks are placeholders.

Their corresponding values are supplied separately:

```python
(username, email)
```

This is called a parameterized query.

The values are handled as SQL parameters instead of being directly combined into the SQL statement.

#### Why is this important?

Consider an unsafe query constructed using string formatting:

```python
query = f"INSERT INTO users VALUES (NULL, '{username}', '{email}')"
```

If user-controlled input is inserted directly into SQL, specially crafted input could change the meaning of the query.

Parameterized queries help prevent SQL injection by separating SQL instructions from supplied data.

Our implementation uses parameterized queries for user registration.

### 5.4 Retrieving a user: `get_user()`

Actual implementation:

```python
def get_user(user_id):
    connection = get_connection()

    try:
        return connection.execute(
            "SELECT * FROM users WHERE user_id = ?",
            (user_id,)
        ).fetchone()

    finally:
        connection.close()
```

The function retrieves a user based on their unique identifier.

**Understanding `fetchone()`**

`fetchone()` retrieves one matching row.

It returns a row when a matching user exists and `None` when no matching user exists.

The comma in `(user_id,)` is important.

It creates a single-element tuple, which is the parameter format expected by the SQLite execution method.

### 5.5 Why separate registration and retrieval?

These functions have different responsibilities:

- `add_user()` inserts a new user.
- `get_user()` retrieves an existing user.

Keeping these operations separate makes the code easier to understand, test, and reuse.

---

## 6. Database Error Handling

The project currently relies on Python and SQLite's built-in exception classes.

It does not have a custom exception module.

### 6.1 SQLite integrity errors

SQLite raises an integrity error when an operation violates a database constraint.

For example:

- Inserting a duplicate username.
- Inserting a duplicate email.
- Inserting a review for a nonexistent user.
- Inserting a review with an invalid rating.

Python exposes this error through:

```python
sqlite3.IntegrityError
```

Example:

```python
try:
    add_user("alice", "alice@example.com")

except sqlite3.IntegrityError:
    print("The username or email already exists.")
```

The example illustrates how a caller could handle a database constraint violation.

The actual `add_user()` function does not catch this exception itself. It closes its connection through `finally`, and the exception propagates to its caller.

### 6.2 Why propagate exceptions?

Allowing an exception to propagate means the calling layer can decide how to respond.

For example:

- A CLI operation can display a user-friendly message.
- A test can verify that duplicate registration raises an exception.
- Another application component can handle the failure differently.

This avoids hiding database failures inside the operation.

### 6.3 Rollback behaviour

The `add_media()` function explicitly performs rollback when an exception occurs.

The `add_user()` function does not explicitly call rollback because its implementation only commits after the INSERT succeeds and always closes the connection.

The important distinction is that explicit rollback handling is present in some operations, not automatically provided by `get_connection()`.

---

## 7. Database Reliability and Referential Integrity

The application uses SQLite foreign keys to maintain relationships between records.

### 7.1 Enabling foreign keys

Every connection created by `get_connection()` executes:

```sql
PRAGMA foreign_keys = ON;
```

Without enabling foreign-key enforcement for a connection, SQLite may not enforce the declared foreign-key constraints through that connection.

### 7.2 Relationships involving users

The `reviews` table references the `users` table:

```sql
FOREIGN KEY (user_id) REFERENCES users(user_id)
    ON DELETE CASCADE
```

The `favourites` table also references the users table:

```sql
FOREIGN KEY (user_id) REFERENCES users(user_id)
    ON DELETE CASCADE
```

### 7.3 Understanding ON DELETE CASCADE

Suppose a user has submitted reviews and added media to their favourites.

If that user is deleted, the database automatically deletes the related review and favourite records.

This prevents orphaned records that reference a user who no longer exists.

The same cascading behaviour is defined for media relationships.

### 7.4 Transaction consistency

A transaction is useful when multiple related database operations must succeed or fail together.

For example, `add_media()` performs:

1. An INSERT into `media`.
2. An INSERT into one subtype table.
3. A COMMIT after both operations succeed.

If the subtype insertion fails, the function rolls back the transaction.

This prevents the common media record from being saved without its corresponding subtype record.

---

## 8. Current Limitations and Possible Improvements

The current implementation is intentionally straightforward, but several improvements are possible.

| Area | Current implementation | Possible improvement |
|---|---|---|
| User validation | Database constraints enforce required and unique values | Add explicit input validation |
| Username comparison | SQLite's default column collation | Consider case-insensitive uniqueness if required |
| Email validation | No format validation in the database operation | Validate email format before insertion |
| Connection management | Explicit connection creation and closing | Introduce a context manager if the project grows |
| Error handling | Built-in Python and SQLite exceptions | Add custom exceptions if clearer application-level error handling becomes necessary |
| Database architecture | Operations directly execute SQL | Introduce repository modules if database complexity increases |

These are possible future improvements, not features currently implemented.

---

## 9. Whiteboard and Interview Defence

### Q1. Why did you use SQLite?

SQLite is a lightweight relational database that stores information in a local database file.

It does not require a separate database server process, making it suitable for a small project and local development.

It also supports relational concepts such as primary keys, foreign keys, constraints, and transactions.

### Q2. Why did you create a separate `get_connection()` function?

It centralizes database connection creation.

If the database path or connection configuration changes, the change can be made in one place.

It also ensures that foreign-key enforcement is enabled whenever a connection is created through this function.

### Q3. Why do you close the connection in `finally`?

The `finally` block executes even when an exception occurs.

Closing the connection there helps ensure that database resources are released.

### Q4. Why use parameterized queries?

Parameterized queries separate SQL statements from user-provided values.

This helps prevent SQL injection and avoids manually constructing SQL strings using untrusted input.

### Q5. Why use a primary key?

A primary key uniquely identifies each user.

It also provides a stable identifier that other tables can reference through foreign keys.

### Q6. Why use UNIQUE constraints?

They prevent duplicate usernames and email values at the database level.

This is important even when multiple operations may attempt to register users concurrently.

### Q7. What happens when a duplicate username is inserted?

SQLite raises an `IntegrityError` because the UNIQUE constraint is violated.

The current `add_user()` function does not catch this error, so it propagates to the caller.

### Q8. What is the difference between commit and rollback?

- `commit()` permanently saves the successful transaction.
- `rollback()` cancels uncommitted changes in the current transaction.

### Q9. Why enable foreign keys for every connection?

SQLite foreign-key enforcement is connection-specific.

Therefore, every connection needs to enable it before performing operations that depend on foreign-key constraints.

### Q10. Why is `add_media()` more transaction-sensitive than `add_user()`?

Adding media involves inserting records into two related tables.

Both insertions must succeed together. If the subtype insertion fails, the common media insertion should also be rolled back.

---

## 10. Completion Checklist

- [x] Database path is derived from the source file location.
- [x] Database directory is created when necessary.
- [x] SQLite connection creation is centralized.
- [x] Foreign-key enforcement is enabled for each connection.
- [x] Users table is created.
- [x] Username and email uniqueness constraints are defined.
- [x] User registration is implemented.
- [x] User retrieval is implemented.
- [x] Parameterized SQL is used.
- [x] Database connections are closed after operations.
- [x] Related media insertions use explicit transaction handling.
- [x] User-management implementation is covered by automated tests.

**Implementation status:** Database initialization and basic user-management operations are implemented. Additional validation and more sophisticated connection management remain possible future improvements.