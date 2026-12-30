# Transactions and Concurrent Operations

## 1. Introduction

A database transaction is a group of database operations treated as one logical unit.

Transactions help maintain data consistency when an operation involves multiple SQL statements.

Concurrency refers to multiple operations executing during overlapping periods.

Our Media Review System uses SQLite and Python's `ThreadPoolExecutor` to support concurrent review submissions during bulk CSV processing.

This document covers:

- Database transactions.
- ACID properties.
- SQLite transaction behaviour.
- Commit and rollback.
- SQLite locking.
- Concurrent reads and writes.
- Connection management.
- Thread-based bulk review processing.
- Database constraints and race conditions.
- Testing transaction and concurrency behaviour.

---

## 2. What Is a Database Transaction?

A transaction is a sequence of database operations that should succeed or fail as a unit.

Consider adding a movie to our application.

The application must:

1. Insert common information into the `media` table.
2. Insert movie-specific information into the `movies` table.

Both operations belong to one logical operation.

What happens if the first insert succeeds but the second insert fails?

Without a transaction, the database could contain a media record without its corresponding movie details.

With a transaction, the application can roll back the operation so that neither insert remains committed.

### 2.1 Transaction Example

```sql
BEGIN TRANSACTION;

INSERT INTO media (
    title,
    media_type,
    genre,
    release_year,
    description
)
VALUES (
    'Interstellar',
    'movie',
    'Sci-Fi',
    2014,
    'A science fiction movie.'
);

INSERT INTO movies (
    media_id,
    director,
    runtime_minutes
)
VALUES (
    1,
    'Christopher Nolan',
    169
);

COMMIT;
```

If an error occurs before the commit, the transaction can be rolled back:

```sql
ROLLBACK;
```

### 2.2 Why Transactions Matter in Our Project

Transactions are important in several operations:

| Operation | Why a transaction matters |
|---|---|
| Add media | Parent and subtype records must be inserted together |
| Add review | Review insertion must be committed successfully |
| Update review | The update must either succeed or fail |
| Add favourite | The favourite insertion must be committed |
| Bulk review | Each review should have its own successful database operation |

---

## 3. ACID Properties

ACID describes four important properties of database transactions.

- Atomicity
- Consistency
- Isolation
- Durability

### 3.1 Atomicity

Atomicity means that a transaction is treated as one unit.

Either all its operations succeed, or none of them are committed.

Example:

```text
Add Movie
    |
    v
Insert into media
    |
    v
Insert into movies
    |
    v
Both succeed?
   / \
 Yes  No
  |    |
Commit Rollback
```

If movie-specific insertion fails, the common media insertion should also be rolled back.

Our `add_media()` operation uses this approach.

### 3.2 Consistency

Consistency means that a transaction should preserve database rules.

Examples of database rules in our project include:

- Usernames must be unique.
- Email addresses must be unique.
- A review must reference an existing user.
- A review must reference existing media.
- A user cannot submit multiple reviews for the same media.
- A rating must satisfy the database's rating constraint.

The database constraints help maintain these rules even when multiple operations are executed.

### 3.3 Isolation

Isolation concerns how concurrent transactions interact with each other.

For example, two users may submit reviews at approximately the same time.

The database must manage their transactions so that one transaction does not corrupt the other.

SQLite allows concurrent readers in many situations but serializes writes: only one writer can hold the necessary write lock at a time.

### 3.4 Durability

Durability means that once a transaction successfully commits, its changes are stored persistently according to the database's durability configuration.

In our project, SQLite stores committed data in the database file:

```text
data/media_reviews.db
```

The data remains available after the Python application exits.

---

## 4. SQLite Transaction Behaviour

SQLite supports transactions using SQL commands and Python's `sqlite3` module.

### 4.1 Beginning a Transaction

A transaction can be started explicitly:

```sql
BEGIN TRANSACTION;
```

SQLite also starts transactions implicitly when appropriate database operations are executed, depending on the connection's transaction configuration.

Python's `sqlite3` module manages transactions according to its connection settings.

### 4.2 Commit

`commit()` permanently applies the changes made in the current transaction.

```python
connection = sqlite3.connect("example.db")

connection.execute(
    "INSERT INTO users (username, email) VALUES (?, ?)",
    ("alice", "alice@example.com")
)

connection.commit()
connection.close()
```

Without committing a pending transaction, its changes may be rolled back when the connection closes.

### 4.3 Rollback

`rollback()` cancels changes made in the current transaction that have not been committed.

```python
connection = sqlite3.connect("example.db")

try:
    connection.execute(
        "INSERT INTO users (username, email) VALUES (?, ?)",
        ("alice", "alice@example.com")
    )

    connection.commit()

except sqlite3.Error:
    connection.rollback()

finally:
    connection.close()
```

The `try`, `except`, and `finally` blocks provide explicit control over database errors and connection cleanup.

### 4.4 Python SQLite Context Managers

Python's SQLite connection supports the `with` statement:

```python
with sqlite3.connect("example.db") as connection:
    connection.execute(
        "INSERT INTO users (username, email) VALUES (?, ?)",
        ("alice", "alice@example.com")
    )
```

Important distinction:

The SQLite connection context manager manages transaction behaviour. It does not automatically close the connection when the `with` block ends.

A separate connection-closing step is still required if the connection is not otherwise managed.

Our project deliberately uses explicit connection handling rather than a custom connection context manager.

---

## 5. Our Project's Connection Management

The `get_connection()` function is defined in:

```text
src/mediareviewsystem/database.py
```

It returns a normal SQLite connection.

Conceptually, it follows this structure:

```python
def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")

    return connection
```

This function:

1. Ensures the database directory exists.
2. Creates a connection to the SQLite database.
3. Enables foreign-key enforcement for that connection.
4. Returns the connection to the calling operation.

It does not automatically commit, roll back, or close the connection.

### 5.1 How Operations Manage Connections

Our database operations explicitly manage the connection lifecycle.

A simplified example:

```python
connection = get_connection()

try:
    connection.execute(
        "INSERT INTO users (username, email) VALUES (?, ?)",
        ("alice", "alice@example.com")
    )

    connection.commit()

except sqlite3.Error:
    connection.rollback()
    raise

finally:
    connection.close()
```

The three important operations are:

| Method | Purpose |
|---|---|
| `commit()` | Saves the transaction |
| `rollback()` | Cancels uncommitted changes |
| `close()` | Releases the connection |

### 5.2 Why Use One Connection Per Operation?

Our operations generally create their own database connection.

For example:

```text
add_review()
    |
    v
get_connection()
    |
    v
Execute SQL
    |
    v
Commit or rollback
    |
    v
Close connection
```

This is useful because:

- Each operation controls its own transaction.
- Connections are not unnecessarily shared between threads.
- One operation can close its connection without affecting another.
- The code has a straightforward lifecycle.

### 5.3 Connection Per Operation Does Not Mean Parallel Writes

Creating separate connections does not make SQLite capable of unlimited simultaneous writes.

Each connection is independent, but SQLite still controls access to the same database file.

Multiple operations may overlap, while SQLite coordinates their access.

---

## 6. SQLite Locking and Concurrency

SQLite uses database locking to coordinate access.

A lock prevents conflicting operations from modifying the database at the same time.

### 6.1 Multiple Readers

Multiple connections can read database information concurrently in many situations.

For example:

```text
Reader A ---> SQLite
Reader B ---> SQLite
Reader C ---> SQLite
```

Readers can generally operate together, although their interaction with writers depends on the journal mode and transaction state.

### 6.2 Multiple Writers

SQLite allows only one writer at a time.

Consider:

```text
Writer A ---> SQLite
Writer B ---> SQLite
Writer C ---> SQLite
```

If Writer A currently holds the write lock, other writers may need to wait.

After the lock becomes available, another writer can proceed.

If a connection cannot obtain the required lock within its configured waiting period, SQLite may raise a locking error.

### 6.3 What Does `database is locked` Mean?

This error indicates that a database operation could not obtain the required lock.

Possible reasons include:

- Another connection is writing.
- A transaction is taking too long.
- A connection is holding a lock.
- Multiple operations are competing for database access.

The correct response is not to assume that all locking errors are harmless.

The application should handle database errors appropriately and keep transactions short.

---

## 7. SQLite Journal Modes

SQLite supports different journal modes that affect how database changes are recorded and how readers and writers interact.

### 7.1 DELETE Journal Mode

DELETE is SQLite's traditional default journal mode.

SQLite uses a rollback journal while a transaction modifies the database.

When the transaction completes successfully, the journal is removed.

This mode is suitable for many small applications.

### 7.2 WAL Mode

WAL stands for Write-Ahead Logging.

In WAL mode, changes are written to a separate write-ahead log before being checkpointed into the main database file.

A major benefit is that readers can generally continue reading while a writer is writing.

However, WAL still permits only one writer at a time.

### 7.3 DELETE vs WAL

| Feature | DELETE | WAL |
|---|---|---|
| Journal storage | Rollback journal | Write-ahead log |
| Multiple readers | Supported | Supported |
| Reader while writer operates | More restrictive | Generally better supported |
| Multiple simultaneous writers | No | No |
| Additional files | Temporary journal | WAL and shared-memory files |
| Checkpointing | Not applicable in the same way | Required |

### 7.4 Which Mode Does Our Project Use?

Our current database initialization does not explicitly enable WAL mode.

Therefore, the project uses SQLite's configured default journal mode.

We should not claim that WAL has been enabled unless the code explicitly configures and verifies it.

WAL could be considered in the future if the application's read/write workload justifies it.

---

## 8. Busy Timeout

SQLite connections can wait for a lock instead of immediately failing.

The connection timeout controls how long SQLite waits when a database is locked.

Python's `sqlite3.connect()` accepts a `timeout` parameter.

Example:

```python
connection = sqlite3.connect(
    "example.db",
    timeout=5
)
```

This configures a five-second timeout.

Our current `get_connection()` uses the normal SQLite connection call without specifying a custom timeout.

### 8.1 Why Is Busy Timeout Useful?

Imagine another operation is writing to SQLite.

Instead of failing immediately, the current operation can wait for the lock to become available.

If the lock is released within the timeout, the operation can continue.

### 8.2 Does Busy Timeout Solve All Concurrency Problems?

No.

It only controls how long SQLite waits for a lock.

It does not:

- Allow multiple simultaneous writers.
- Prevent application-level race conditions.
- Fix long-running transactions.
- Guarantee that every operation succeeds.
- Replace proper transaction handling.

---

## 9. Transaction Duration

A transaction should remain open only as long as necessary.

Long-running transactions can increase contention and make other operations wait.

Consider:

```text
Transaction A:
    Start
    Perform database work
    Wait for unrelated task
    Perform more database work
    Commit
```

The unrelated waiting time unnecessarily extends the transaction.

A better approach is:

```text
Transaction A:
    Start
    Perform database work
    Commit

Then:
    Perform unrelated task
```

Our project performs relatively small database operations and commits after the required SQL statements.

This keeps transaction boundaries understandable.

---

## 10. Race Conditions

A race condition occurs when the result of an operation depends on the timing or order of concurrent operations.

### 10.1 Example: Duplicate Reviews

Our database prevents the same user from reviewing the same media more than once.

The `reviews` table has a unique constraint involving:

```sql
UNIQUE(user_id, media_id)
```

Consider two requests from the same user for the same media:

```text
Request A                 Request B
    |                         |
    v                         v
Check for existing review    Check for existing review
    |                         |
    v                         v
No review found              No review found
    |                         |
    v                         v
Attempt INSERT               Attempt INSERT
```

If the application only checks for an existing review before inserting, both requests might initially observe that no review exists.

### 10.2 Why Database Constraints Matter

The unique constraint is enforced by SQLite itself.

Even if two operations attempt to insert the same user/media combination, SQLite cannot commit two rows that violate the constraint.

One insertion can succeed, while the other receives an integrity error.

This is why application-level validation and database constraints should work together.

### 10.3 General Principle

Application validation improves user experience.

Database constraints provide the final protection for data integrity.

Neither should be treated as a replacement for the other.

---

## 11. `BEGIN DEFERRED` and `BEGIN IMMEDIATE`

SQLite supports different transaction-start behaviours.

Two important modes are `DEFERRED` and `IMMEDIATE`.

### 11.1 BEGIN DEFERRED

A deferred transaction does not immediately acquire a write lock.

The transaction starts, and the required lock is acquired when the first database operation needs it.

Example:

```sql
BEGIN DEFERRED;
```

This is SQLite's usual default transaction-start behaviour.

### 11.2 BEGIN IMMEDIATE

An immediate transaction attempts to acquire the write transaction at the beginning.

Example:

```sql
BEGIN IMMEDIATE;
```

If another writer already holds the necessary lock, SQLite may wait or return a locking error according to the configured timeout.

### 11.3 When Is BEGIN IMMEDIATE Useful?

It can be useful when an operation is known to perform writes and should obtain write access before doing additional work.

However, acquiring a write transaction earlier can increase contention.

### 11.4 Does Our Project Use Either Explicitly?

Our current application does not explicitly issue `BEGIN IMMEDIATE`.

It relies on Python's normal SQLite transaction behaviour.

We should not describe explicit transaction-start modes as implemented features.

---

## 12. Atomic Operations in Our Project

### 12.1 Creating Media

Our `add_media()` operation inserts information into two tables:

1. `media`
2. The corresponding subtype table: `movies`, `web_shows`, or `songs`.

The parent and subtype insertions are part of one database transaction.

If an error occurs, the operation rolls back.

This prevents an incomplete media record from being committed.

### 12.2 Submitting a Review

Our `add_review()` operation:

1. Opens a database connection.
2. Inserts the review.
3. Commits the transaction.
4. Invalidates the Redis cache for that media.
5. Closes the connection.

If the database insertion fails, the operation rolls back and handles the error.

Cache invalidation happens after the database commit.

### 12.3 Updating a Review

Our `update_review()` operation:

1. Opens a connection.
2. Updates the review belonging to the specified user and media.
3. Commits the database operation.
4. Checks whether a row was updated.
5. Invalidates the corresponding cache when an update occurred.
6. Closes the connection.

### 12.4 Adding a Favourite

Our `add_favourite()` operation uses:

```sql
INSERT OR IGNORE
```

This prevents a duplicate favourite from creating another row when the unique user/media constraint is violated.

The operation commits its database changes.

### 12.5 Bulk CSV Import

Our bulk-review feature processes CSV rows using `ThreadPoolExecutor`.

Each worker calls the normal review operation.

This means each review submission gets its own database connection and transaction.

The result is not one large transaction for the entire CSV file.

Instead, individual review submissions can succeed or fail independently.

---

## 13. Connection Per Operation

Our implementation uses a straightforward connection-per-operation approach.

### 13.1 Advantages

- Easy to understand.
- Clear transaction ownership.
- Independent connection lifecycle.
- Suitable for the current project.
- Avoids sharing one SQLite connection across worker threads.

### 13.2 Limitations

Opening connections repeatedly has some overhead.

SQLite also has limitations when many writers compete for the same database.

For our current learning project, the simplicity is useful and the workload is small.

### 13.3 Why Not Use a Shared Connection?

Sharing one connection across multiple worker threads can create problems if operations interfere with one another.

It can also make transaction ownership difficult to understand.

Our bulk-review workers therefore use separate connections through the existing operations.

---

## 14. Concurrent Access from Threads and Processes

Concurrency means that multiple operations can make progress during overlapping periods.

It does not necessarily mean that every operation executes at the exact same instant.

### 14.1 Threads

Python provides tools for running work through multiple threads.

Our project uses:

```python
from concurrent.futures import ThreadPoolExecutor
```

The bulk-review operation submits review-processing tasks to a thread pool.

Conceptually:

```text
CSV File
   |
   v
Read rows
   |
   v
ThreadPoolExecutor
   |
   +------ Worker 1 ------> add_review()
   |
   +------ Worker 2 ------> add_review()
   |
   +------ Worker 3 ------> add_review()
   |
   +------ Worker 4 ------> add_review()
                         |
                         v
                       SQLite
```

Each worker calls the review operation independently.

### 14.2 Why Use Separate Connections?

Each worker should manage its own database connection.

This avoids sharing a single connection between workers.

The existing `add_review()` operation already opens and closes its own connection, so the bulk-processing code can reuse it.

### 14.3 Does ThreadPoolExecutor Make SQLite Writes Parallel?

No.

`ThreadPoolExecutor` allows multiple tasks to execute concurrently.

However, SQLite serializes writes to the same database.

The workers may overlap in execution, but their actual database write transactions are coordinated by SQLite.

### 14.4 Threads vs Processes

| Feature | Threads | Processes |
|---|---|---|
| Memory | Shared process memory | Separate process memory |
| Communication | Easier through shared memory | Requires inter-process communication |
| Database connections | Should be managed independently | Each process needs its own connection |
| SQLite write limitation | Still applies | Still applies |
| Our bulk-review implementation | Uses threads | Not used |

Separate CLI invocations also create independent application processes. SQLite still coordinates their access to the same database file.

### 14.5 Thread Safety Is Not Write Scalability

Using separate connections helps avoid unsafe connection sharing.

It does not remove SQLite's single-writer limitation.

For a small application, SQLite can be perfectly suitable.

If the system eventually requires many simultaneous database writers, a client-server database such as PostgreSQL may be more appropriate.

---

## 15. Error Handling and Lock Errors

Database operations can fail for several reasons.

Examples include:

- Unique constraint violations.
- Foreign-key violations.
- Database locking.
- Invalid SQL.
- Connection failures.

Our operations use exception handling and rollback where appropriate.

### 15.1 Integrity Errors

An integrity error means that a database constraint has been violated.

For example, attempting to insert a duplicate review may violate:

```sql
UNIQUE(user_id, media_id)
```

This should not be blindly retried because retrying the same invalid insert will not solve the constraint violation.

### 15.2 Database Lock Errors

A lock error may occur when a connection cannot obtain the necessary database lock.

Possible ways to reduce lock-related problems include:

- Keeping transactions short.
- Avoiding unnecessary database work inside transactions.
- Using appropriate connection timeouts.
- Avoiding unsafe connection sharing.
- Considering bounded retry logic when the operation is safe to retry.

### 15.3 Does Our Project Implement Retry Logic?

Our current implementation does not include a dedicated bounded retry mechanism for SQLite lock errors.

We should not claim that lock retries or exponential backoff are implemented.

These are possible improvements if the workload begins to produce lock-related failures.

### 15.4 Why Retrying Requires Care

A retry is safe only when the application understands whether the previous operation committed.

For example, retrying an operation after an uncertain commit can create duplicate side effects unless the operation is designed to be idempotent.

Database constraints and careful transaction handling help, but they do not remove the need to reason about retry behaviour.

---

## 16. Optimistic and Pessimistic Concurrency

These are two general approaches to coordinating concurrent changes.

### 16.1 Pessimistic Concurrency

Pessimistic concurrency assumes that conflicts may occur and uses locking to prevent conflicting operations.

SQLite uses locking to coordinate database access.

### 16.2 Optimistic Concurrency

Optimistic concurrency allows operations to proceed and checks whether the underlying data changed before applying an update.

A common implementation uses a version column.

For example:

```sql
UPDATE media
SET title = ?,
    version = version + 1
WHERE media_id = ?
AND version = ?;
```

If another operation changed the record first, the expected version no longer matches.

The update affects zero rows, indicating a conflict.

### 16.3 Do We Use Version Columns?

No.

Our current schema does not implement version-based optimistic concurrency.

For the current project, SQLite transactions and database constraints are sufficient for the implemented operations.

---

## 17. Testing Transactions and Concurrency

Testing should verify both successful operations and failure behaviour.

Our project uses pytest.

The current test suite contains 27 tests in total.

### 17.1 Successful Commit

A test should verify that an inserted record can be retrieved after the operation completes.

### 17.2 Rollback

A test should verify that a failed multi-step operation does not leave partially inserted records.

Media creation is an important example because it involves a parent row and a subtype row.

### 17.3 Constraint Tests

Our tests cover database integrity behaviour, including duplicate user information and duplicate reviews.

The database constraints should reject invalid duplicate records.

### 17.4 Concurrent Review Test

Our project includes a concurrency test that submits reviews for the same media using multiple users.

The test uses separate review operations, which obtain independent SQLite connections.

It verifies that the submitted reviews are stored successfully.

The test demonstrates overlapping task execution and SQLite's ability to coordinate the writes.

It does not prove that SQLite performs simultaneous writes.

### 17.5 Important Testing Distinction

A concurrency test should not claim more than it actually verifies.

Our current test verifies concurrent submissions from different users.

It does not specifically test a race where the same user attempts to submit the same media review simultaneously.

The unique database constraint is the protection against that duplicate combination.

### 17.6 Run the Test Suite

```powershell
uv run pytest -v
```

Latest recorded result:

```text
27 passed
```

---

## 18. Operational Considerations

### 18.1 Database Backups

The SQLite database is stored as a file:

```text
data/media_reviews.db
```

Because it contains permanent application data, it should be backed up.

For a production application, use SQLite's backup facilities or another safe backup procedure rather than copying a database file while it is being actively modified without considering journal behaviour.

### 18.2 WAL Checkpointing

If WAL mode is enabled in the future, SQLite periodically checkpoints changes from the WAL file into the main database.

Our current implementation does not explicitly enable WAL, so WAL checkpoint management is not part of the current application.

### 18.3 Avoid Long-Running Transactions

Transactions should contain only the database work required for the operation.

Do not keep a transaction open while performing unrelated work such as waiting for user input or processing a large external file.

### 18.4 Database File Location

The database path is calculated relative to the project root.

This keeps the database in the project's `data` directory rather than depending on the terminal's current working directory.

---

## 19. Current Implementation Status

| Feature | Status |
|---|---|
| SQLite database transactions | Implemented |
| Explicit commit handling | Implemented |
| Rollback on database errors | Implemented in relevant write operations |
| Connection cleanup | Implemented |
| Foreign-key enforcement | Enabled per connection |
| Separate connection per operation | Implemented |
| Atomic media creation | Implemented |
| Review insertion and update | Implemented |
| Duplicate review constraint | Implemented |
| Bulk CSV processing | Implemented |
| ThreadPoolExecutor | Implemented |
| Concurrent review test | Implemented |
| Explicit WAL configuration | Not implemented |
| Explicit BEGIN IMMEDIATE | Not implemented |
| Dedicated lock retry mechanism | Not implemented |
| Optimistic version columns | Not implemented |

---

## 20. Important Design Decisions

| Decision | Reason |
|---|---|
| Use SQLite transactions | Maintain database consistency |
| Commit after successful operations | Persist changes |
| Roll back failed operations | Avoid partial database changes |
| Close connections explicitly | Release database resources |
| Use one connection per operation | Keep transaction ownership simple |
| Use database constraints | Protect data integrity |
| Use ThreadPoolExecutor for bulk processing | Allow multiple review tasks to overlap |
| Reuse add_review() | Keep bulk and individual review logic consistent |
| Avoid claiming parallel writes | SQLite serializes writes |
| Avoid unnecessary retry logic | Keep the current implementation simple |

---

## 21. Whiteboard and Interview Preparation

### Q1. What is a database transaction?

A transaction is a group of database operations treated as one logical unit.

### Q2. What are ACID properties?

- Atomicity: all operations succeed or none are committed.
- Consistency: database rules remain valid.
- Isolation: concurrent transactions are coordinated.
- Durability: committed changes are persisted.

### Q3. Why are transactions important?

They prevent incomplete database operations and help maintain data integrity.

### Q4. What is a race condition?

A race condition occurs when concurrent operations produce results that depend on their execution timing or order.

### Q5. Why is application-level duplicate checking insufficient?

Two requests can both check for a record before either inserts it. A database unique constraint provides final protection.

### Q6. How does SQLite handle concurrent writes?

SQLite allows only one writer at a time. Other writers may wait for the required lock or receive a locking error.

### Q7. What is WAL mode?

Write-Ahead Logging is a SQLite journal mode that improves reader/writer concurrency by allowing readers to continue while a writer is writing in many situations.

It does not allow multiple simultaneous writers.

### Q8. What is a busy timeout?

It controls how long SQLite waits when a required database lock is unavailable.

### Q9. Why should transactions be short?

Long transactions can hold locks longer and increase contention.

### Q10. What is the difference between `BEGIN DEFERRED` and `BEGIN IMMEDIATE`?

A deferred transaction waits until a write operation needs the write lock. An immediate transaction attempts to obtain the write transaction at the beginning.

### Q11. Why does our project use separate connections?

Each operation manages its own database connection and transaction, avoiding unnecessary connection sharing between workers.

### Q12. Does ThreadPoolExecutor make SQLite writes simultaneous?

No. It allows tasks to overlap, but SQLite coordinates writes and permits only one writer at a time.

### Q13. What is the difference between threads and processes?

Threads share the same process memory, whereas processes have separate memory spaces. Both still need independent database connections when accessing SQLite concurrently.

### Q14. What is a database constraint?

A database constraint is a rule enforced by the database to protect data integrity.

### Q15. Why use a unique constraint for reviews?

It prevents the same user from creating multiple reviews for the same media item.

### Q16. Does our project implement exponential backoff?

No. A dedicated bounded retry mechanism has not been implemented.

### Q17. When might PostgreSQL become a better choice?

When the application requires greater concurrent write capacity, more advanced database features, or a client-server database architecture.

---

## 22. Whiteboard Exercise

Explain the following flow:

```text
             Bulk CSV File
                   |
                   v
             Read CSV Rows
                   |
                   v
           ThreadPoolExecutor
                   |
          +--------+--------+
          |        |        |
          v        v        v
        Task A   Task B   Task C
          |        |        |
          v        v        v
      Connection Connection Connection
          |        |        |
          v        v        v
        INSERT   INSERT   INSERT
          |        |        |
          +--------+--------+
                   |
                   v
             SQLite Locking
                   |
                   v
          Writes Coordinated
                   |
                   v
          Individual Commits
```

Be prepared to answer:

1. Why does every task need its own connection?
2. Why can tasks overlap but writes still be serialized?
3. What happens when a duplicate review is submitted?
4. Why is each review committed independently?
5. What happens if one review fails?
6. How do database constraints protect the data?
7. Why should transactions remain short?

---

## 23. Final Summary

Transactions protect database consistency by grouping related operations into logical units.

SQLite supports concurrent access but serializes writes.

Our project uses explicit connection management, commit and rollback operations, database constraints, and separate connections for independent operations.

Bulk review processing uses `ThreadPoolExecutor` to allow multiple review tasks to overlap.

The important distinction is:

**Concurrent task execution does not mean simultaneous SQLite writes.**

SQLite remains responsible for coordinating database access and protecting the integrity of committed data.