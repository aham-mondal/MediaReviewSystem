# Bulk CSV Processing

## 1. Introduction

The Media Review System supports submitting multiple reviews using a CSV (Comma-Separated Values) file.

Instead of manually submitting every review through the CLI, a user can prepare a CSV file containing multiple review records and submit them together.

The project implements bulk review processing using:

- Python's built-in `csv` module.
- `ThreadPoolExecutor` from `concurrent.futures`.
- The existing `add_review()` function from `operations.py`.
- SQLite for persistent storage.

The implementation is present in:

```text
media_review.py
```

The bulk-processing feature demonstrates file handling, data conversion, function reuse, exception handling, and concurrent task execution.

## 2. What Is CSV?

CSV stands for Comma-Separated Values.

It is a plain-text format used to store tabular data.

Example:

```csv
media_id,rating,comment
1,5,Excellent movie
2,4,Interesting story
3,5,Great song
```

Each line represents a record, and commas separate the values.

The first line normally contains column names, also called headers.

### 2.1 Why use CSV?

CSV is useful because:

- It is simple to create and read.
- It can be opened using spreadsheet applications.
- It is supported by many programming languages.
- It is suitable for importing and exporting tabular data.
- It does not require a specialized database client.

### 2.2 Project objective

The objective is to allow a user to submit several reviews using one command.

The user provides:

1. A CSV filename.
2. A valid user ID.

The CSV file supplies the media ID, rating, and review comment for each record.

## 3. CSV File Structure

The project's example file is:

```text
reviews.csv
```

Its contents are:

```csv
media_id,rating,comment
1,5,Excellent movie
2,4,Interesting story
3,5,Great song
4,4,Very entertaining
5,5,Excellent series
6,4,Good music
```

### 3.1 Understanding the columns

| Column | Purpose | Example |
|---|---|---|
| `media_id` | Identifies the media being reviewed | `1` |
| `rating` | Rating given by the user | `5` |
| `comment` | Review text | `Excellent movie` |

The user ID is supplied separately through the CLI. It is not repeated in every CSV row.

### 3.2 Why use a header row?

A header identifies the meaning of each column.

Without headers, code would have to rely on fixed positions:

```python
media_id = row[0]
rating = row[1]
comment = row[2]
```

With named columns, the data can be accessed using meaningful names:

```python
media_id = row["media_id"]
rating = row["rating"]
comment = row["comment"]
```

This makes the code easier to understand.

## 4. Python CSV Module

Python provides the built-in `csv` module.

It supports reading and writing CSV files without requiring an external package.

A basic example:

```python
import csv

with open("reviews.csv", "r") as file:
    reader = csv.DictReader(file)

    for row in reader:
        print(row)
```

`csv.DictReader` reads each row and represents it as a dictionary.

For example:

```python
{
    "media_id": "1",
    "rating": "5",
    "comment": "Excellent movie"
}
```

Notice that the values are strings, including the numeric values.

Therefore, numeric values need conversion before being passed to database functions that expect integers.

### 4.1 Why use `DictReader`?

It makes the code easier to read because values can be accessed by column name instead of numeric position.

It also makes the implementation less dependent on the physical order of columns, provided the expected headers are present.

### 4.2 Why numeric conversion is necessary

CSV is a text-based format.

Even if a value looks like a number:

```csv
media_id,rating
1,5
```

Python initially reads it as text:

```python
"1"
"5"
```

Convert it before calling the review function:

```python
media_id = int(row["media_id"])
rating = int(row["rating"])
```

If a value cannot be converted, Python raises `ValueError`.

For example:

```python
int("five")
```

raises a `ValueError`.

This is an important input-validation consideration when processing external files.

## 5. Reusing Existing Review Logic

The bulk-processing feature should not implement a second version of review insertion.

The project already has:

```python
add_review(user_id, media_id, rating, review_text)
```

inside:

```text
src/mediareviewsystem/operations.py
```

The bulk processor uses this function for each CSV record.

This is important because the existing function already handles:

- Database insertion.
- Parameterized SQL.
- Transaction commit and rollback.
- Database connection closing.
- Redis cache invalidation after a successful review insertion.

### 5.1 Why not insert directly into SQLite from the CSV code?

Duplicating SQL inside the CSV processor would create two implementations of review insertion.

If the review logic changed later, both implementations would need updating.

Reusing `add_review()` avoids this duplication.

### 5.2 Responsibility separation

| Component | Responsibility |
|---|---|
| `media_review.py` | Reads CLI arguments and coordinates bulk processing |
| CSV module | Reads CSV records |
| `process_review_row()` | Processes an individual row |
| `operations.add_review()` | Performs the actual review insertion |
| `database.py` | Creates SQLite connections and database tables |

The bulk processor coordinates existing functionality instead of replacing it.

## 6. Concurrent Processing

The project uses `ThreadPoolExecutor` from Python's `concurrent.futures` module.

A thread pool allows multiple tasks to be submitted to a group of worker threads.

Instead of processing every CSV record sequentially, the application can submit row-processing tasks to the executor.

Conceptually:

```text
CSV file
   |
   v
Read records
   |
   v
Submit row-processing tasks
   |
   +----------+----------+
   |          |          |
   v          v          v
 Worker 1   Worker 2   Worker 3
   |          |          |
   v          v          v
add_review  add_review  add_review
   |          |          |
   +----------+----------+
              |
              v
        SQLite database
```

### 6.1 What is a thread?

A thread is a sequence of execution within a process.

A process can have multiple threads working on different tasks.

Threads share the process's memory, but each thread has its own execution flow.

### 6.2 What is ThreadPoolExecutor?

`ThreadPoolExecutor` manages a pool of worker threads.

Instead of manually creating and managing threads, the application submits tasks to the executor.

Example:

```python
from concurrent.futures import ThreadPoolExecutor

def print_number(number):
    print(number)

with ThreadPoolExecutor(max_workers=3) as executor:
    executor.submit(print_number, 1)
    executor.submit(print_number, 2)
    executor.submit(print_number, 3)
```

Here:

- `max_workers=3` allows up to three worker threads.
- `submit()` schedules a function call.
- The executor manages the worker threads.

The example demonstrates the concept. The actual project submits review-processing tasks.

### 6.3 Why use threads for this feature?

Each review insertion involves database I/O.

Threads allow multiple review tasks to be scheduled without requiring the main thread to process every record one by one.

However, concurrent task execution does not mean SQLite can perform unlimited simultaneous writes.

SQLite coordinates database writes and may make one writer wait while another transaction is active.

Therefore, using threads does not guarantee that the entire CSV import will finish faster.

### 6.4 Separate database connections

Each call to `operations.add_review()` obtains its own database connection through `get_connection()`.

This is important because the worker tasks should not share one SQLite connection across multiple threads.

The current design is:

```text
Worker 1 -> Connection 1 -> SQLite
Worker 2 -> Connection 2 -> SQLite
Worker 3 -> Connection 3 -> SQLite
```

SQLite still manages write access to the database file.

## 7. Transaction Management

Each review insertion is handled by the existing `add_review()` function.

That function performs its own transaction:

1. Open a connection.
2. Execute the INSERT statement.
3. Commit if successful.
4. Roll back if an exception occurs.
5. Close the connection.

This means each review is handled independently.

### 7.1 Transaction per review

Suppose the CSV contains five rows.

If the first four reviews are successfully inserted but the fifth fails, the earlier committed reviews are not automatically rolled back.

This is because they belong to separate transactions.

Example:

| CSV row | Result |
|---|---|
| 1 | Success |
| 2 | Success |
| 3 | Success |
| 4 | Success |
| 5 | Failure |

The first four reviews remain stored.

This is a form of partial success.

### 7.2 Why not use one transaction for the entire file?

A single transaction could make the complete import all-or-nothing.

However, it would also mean one invalid record could cause every valid record to be rolled back.

The current implementation reuses `add_review()`, so each review has its own transaction.

This keeps the implementation straightforward and makes individual failures easier to isolate.

### 7.3 Important limitation

The current implementation does not provide a single atomic transaction for the complete CSV file.

If the business requirement changes to all-or-nothing imports, the bulk-processing design would need to change.

## 8. Row Processing and Error Handling

Each CSV row is processed separately through the row-processing function.

The general process is:

1. Read the row.
2. Extract its media ID.
3. Extract its rating.
4. Extract its comment.
5. Convert numeric values.
6. Call `add_review()`.
7. Report whether the row was successful.

Potential problems include:

| Problem | Possible result |
|---|---|
| Invalid media ID text | Integer conversion error |
| Invalid rating text | Integer conversion error |
| Media ID does not exist | Database integrity error |
| User ID does not exist | Database integrity error |
| Duplicate review | Unique constraint error |
| Missing file | File-related error |
| Invalid CSV structure | Missing or malformed values |

The review operation remains responsible for database-level rules.

### 8.1 Why handle errors per row?

A bulk file can contain many records.

If one row is invalid, it is useful to identify that row rather than treating the entire import as a single unexplained failure.

Row-level error reporting makes debugging easier.

### 8.2 Database constraints still matter

Even if the CSV contains valid-looking data, SQLite remains responsible for enforcing database constraints.

For example, the reviews table prevents duplicate reviews by the same user for the same media item.

The CSV processor should not assume that every row will succeed.

## 9. Running Bulk Review Processing

The CLI supports:

```powershell
uv run python .\media_review.py --bulk-review reviews.csv --user-id 4
```

This command:

- Selects `reviews.csv`.
- Uses user ID `4` for the imported reviews.
- Processes the CSV records.
- Submits each review through the existing review operation.

The user ID must refer to a user present in the database.

### 9.1 Example CSV

```csv
media_id,rating,comment
1,5,Excellent movie
2,4,Interesting story
3,5,Great song
```

The same user ID is used for all three rows.

### 9.2 Expected behaviour

When the file is valid and the user and media records exist, the reviews are inserted.

The actual result depends on the current database contents. For example, a duplicate review may fail because the same user has already reviewed that media item.

## 10. Important Design Decisions

| Decision | Reason |
|---|---|
| CSV input | Simple format for bulk review data |
| `csv.DictReader` | Access fields by column name |
| Numeric conversion | CSV values are initially strings |
| Reuse `add_review()` | Avoid duplicate database logic |
| ThreadPoolExecutor | Schedule multiple row-processing tasks |
| Separate connections | Avoid sharing a SQLite connection across workers |
| Transaction per review | A failed row does not undo previously committed rows |

## 11. Limitations and Future Improvements

The current implementation is suitable for the project's demonstration scope, but a production-grade import system could be expanded.

Possible improvements include:

### 11.1 Detailed import summary

A future version could report:

- Total rows.
- Successful rows.
- Failed rows.
- Failure reasons.
- Row numbers.

### 11.2 Header validation

A more defensive importer could explicitly verify that the CSV contains all required columns before processing any rows.

### 11.3 Better row-level error reports

The application could include the CSV row number and the exact reason for each failed record.

### 11.4 Import size limits

A production application could enforce file-size and row-count limits to prevent excessively large imports.

### 11.5 All-or-nothing import

If required by the business rules, the application could validate all records first and insert them within a single transaction.

This would require a different transaction design from the current per-review approach.

### 11.6 Idempotency

Running the same import more than once can encounter duplicate-review constraints.

A future import system could maintain an import identifier or record-level status to track which records have already been processed.

## 12. Testing Strategy

The bulk-processing implementation should be tested for:

- A valid CSV file.
- Multiple review records.
- Invalid numeric values.
- Missing or invalid media IDs.
- Duplicate reviews.
- Missing CSV files.
- Invalid CSV headers.
- Partial success when individual records fail.

The current project has 27 passing automated tests. The test suite covers core database operations, reviews, favourites, notifications, media, users, and concurrent review submissions.

Do not confuse the successful manual bulk CSV run with comprehensive automated testing of every CSV error case.

Run the complete suite:

```powershell
uv run pytest -v
```

## 13. Whiteboard and Interview Preparation

### Q1. What is CSV?

CSV is a plain-text format used to represent tabular data, usually with comma-separated values and a header row.

### Q2. What is `csv.DictReader`?

It reads CSV rows and represents each row as a dictionary, using the header names as keys.

### Q3. Why are CSV values strings?

CSV is a text-based format. Numeric values must be converted into integers or other appropriate types before numeric operations or database insertion.

### Q4. What is ThreadPoolExecutor?

It is a Python utility that manages a pool of worker threads and allows functions to be submitted as tasks.

### Q5. Why use threads in bulk processing?

Threads allow multiple I/O-oriented tasks to be scheduled concurrently. They can help with task coordination, although SQLite still serializes writes.

### Q6. Does using multiple threads mean SQLite writes happen simultaneously?

No. SQLite coordinates write access. Multiple threads can submit work, but SQLite does not allow unlimited simultaneous writers.

### Q7. Why does every worker use a separate connection?

A SQLite connection should not be shared between worker threads in this implementation. Each call to `add_review()` creates and manages its own connection.

### Q8. Why reuse `add_review()`?

It avoids duplicating database logic and ensures bulk review insertion follows the same transaction, validation, and cache-invalidation behaviour as an individual review.

### Q9. What is partial success?

Partial success means some records are processed successfully while other records fail.

Because each review uses its own transaction, earlier successful inserts remain committed when another row fails.

### Q10. What happens if a duplicate review appears in the CSV?

The database's unique constraint prevents the same user from reviewing the same media item twice. The insertion fails rather than creating a duplicate review.

### Q11. Is the complete CSV import one transaction?

No. Each review insertion is handled independently by `add_review()`.

### Q12. How could you improve the importer?

I could add explicit header validation, detailed row-level errors, an import summary, file-size limits, and import tracking.

## 14. Final Summary

The Media Review System supports bulk review submission through CSV files.

The implementation:

- Reads CSV records.
- Converts numeric values.
- Uses `ThreadPoolExecutor` to schedule row-processing tasks.
- Reuses the existing `add_review()` operation.
- Uses separate SQLite connections for worker operations.
- Handles each review in its own transaction.

The key design decision is reusing existing review logic rather than implementing another database insertion path.

The current implementation is intentionally simple. More advanced features such as atomic whole-file imports, comprehensive import reports, and idempotency tracking remain possible future improvements.