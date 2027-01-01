# Transactions and Concurrency

## 1. Transaction

A group of database changes that **all happen or none happen**.

- `commit()`: save the changes.
- `rollback()`: cancel changes that are not yet saved.

Python's `sqlite3` starts a transaction automatically before an `INSERT`,
`UPDATE` or `DELETE`.

Used here:

| Function | Saved together |
|---|---|
| `add_media` | the `media` row and the movie/show/song row |
| `add_review` | the review and its alerts |

## 2. ACID

| Letter | Meaning | Example |
|---|---|---|
| Atomicity | all or nothing | no movie without movie details |
| Consistency | rules stay true | rating always 1 to 5 |
| Isolation | transactions do not see each other's unsaved work | two reviews at once |
| Durability | saved data stays saved | still there after closing the app |

## 3. Concurrency

**Concurrency** means several tasks in progress at the same time. Here it
happens in two ways:

1. **Threads:** `--bulk-review` uses up to 5 threads in one program.
2. **Processes:** several terminals run the CLI at once, by the same user or by
   different users.

In both cases each task opens **its own connection**.

## 4. SQLite locking

Many can read, but only **one writes at a time**. Others wait. We allow up to
10 seconds (`sqlite3.connect(DB_PATH, timeout=10)`); after that you would see
"database is locked". Writes here take milliseconds.

```text
Terminal 1 ──┐
Terminal 2 ──┼──► queue for the write lock ──► SQLite file
Thread 1..5 ─┘
```

## 5. Race condition

A **race condition** is when the result depends on who gets there first.

Example: the same user submits the same review from two terminals. Checking
first in Python would not be safe, because both checks could pass. The
`UNIQUE(user_id, media_id)` rule is safe: one insert wins and the other gets an
error.

## 6. Questions you may be asked

**Do threads write at the same time?** No. Tasks overlap, but SQLite takes the
writes one by one.

**What is the GIL?** In standard Python, only one thread runs Python code at a
time. Threads still help when tasks are waiting for files or databases.

**Threads or processes?** Threads share memory inside one program. Processes
are separate programs.

**Why not share one connection?** One thread could commit or roll back another
thread's work.

**How is it tested?** A test submits five reviews from five threads and checks
that all are stored. Separate terminals are shown in the demo.

**When would you move to PostgreSQL?** When many users write at the same time.
