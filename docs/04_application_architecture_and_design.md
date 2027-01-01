# Application Architecture

## 1. The picture to draw

```text
                 User types a command
                          │
                          ▼
                  media_review.py            (CLI: reads input, prints output)
                          │
                          ▼
                   operations.py             (the work: SQL and rules)
          ┌───────────┬───┴────────┬───────────────┐
          ▼           ▼            ▼               ▼
     factory.py    cache.py   database.py   notifications.py
          │           │            │               │
          ▼           ▼            ▼               │
     models.py      Redis        SQLite ◄──────────┘
```

The CLI also calls `notifications.py` directly to show alerts, and calls
`initialize_database()` when it starts.

## 2. What each part does

| File | One job | It does not |
|---|---|---|
| `media_review.py` | Talk to the user | write SQL |
| `operations.py` | Do the work | read command-line arguments |
| `database.py` | Connect and create tables | contain business rules |
| `factory.py` | Check input and create media objects | save anything |
| `models.py` | Describe media data | contain logic |
| `cache.py` | Talk to Redis | know about SQL |
| `notifications.py` | Create and show alerts | add reviews |

This is called **separation of concerns**: each file has one reason to change.

## 3. Flow: adding a review

```text
--review 1 5 "Great" --user-id 2
   1. media_review.py turns "1" and "5" into numbers and checks the user
   2. operations.add_review() inserts the review
   3. notify_new_review() saves an alert for users who favourited media 1
   4. commit (review and alerts are saved together)
   5. clear_cached_reviews(1) deletes the old Redis entry
```

## 4. Flow: reading reviews

```text
--reviews 1
   1. Ask Redis for "reviews:1"
   2. Found      → print it (cache hit)
   3. Not found  → query SQLite, store in Redis for 300 seconds, print
```

## 5. Error handling

Functions **raise** errors. Only `main()` **catches** them and prints a
friendly message:

| Error | Example |
|---|---|
| `sqlite3.Error` | duplicate username, rating 9 |
| `ValueError` | "abc" typed as a number |
| `OSError` | CSV file not found |
| `EOFError`, `KeyboardInterrupt` | Ctrl+C while being asked something |

Bulk review also catches errors for each row, so one bad row does not stop the
others.

## 6. Design patterns

| Pattern | Where | Purpose |
|---|---|---|
| Factory | `factory.py` | Create the right media class |
| Observer | `notifications.py` | Alert many users about one review |
| Cache-aside | `operations.py` and `cache.py` | Check the cache, then the database |

## 7. Questions you may be asked

**What architecture is this?** A simple modular design: CLI, operations, then
storage.

**Why no service or repository layers?** The project is small. Extra layers
would add files without making it easier to understand.

**What would you change if it grew?** Split `operations.py` into users, media
and reviews; add login; use PostgreSQL if many people write at once.

**Could you add a web page later?** Yes. It would call the same functions in
`operations.py`, because they do not depend on the CLI.
