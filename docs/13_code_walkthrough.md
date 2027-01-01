# Code Walkthrough, Line by Line

Open each source file beside this document. Read in this order: from the data
up to the commands.

## 0. Python words used everywhere

| Code | Meaning |
|---|---|
| `import x` / `from x import y` | use code from another file |
| `def name(a, b=1):` | a function; `b` has a default |
| `"""text"""` | a docstring, or a long string such as SQL |
| `f"ID {x}"` | put the value of `x` inside the text |
| `(a,)` | a tuple with one item |
| `try / except / finally` | run, handle an error, always clean up |
| `raise` | report an error to the caller |
| `for a, b in rows:` | loop and split each row into two names |

## 1. `database.py`

```python
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "data" / "media_reviews.db"
```

- `__file__`: this file. `.resolve()`: its full path.
- `.parents[2]`: go up: `mediareviewsystem` → `src` → project folder.
- `/` joins path parts.

```python
def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)   # make data/ if missing
    connection = sqlite3.connect(DB_PATH, timeout=10)    # open; wait if busy
    connection.execute("PRAGMA foreign_keys = ON")       # enforce foreign keys
    return connection
```

`initialize_database()` runs one `CREATE TABLE IF NOT EXISTS` per table, then
`commit()`. On any error it calls `rollback()`, and `raise` passes the error on.
`finally` closes the connection. The column rules are explained in
[02 Database](02_database_and_user_management.md).

`if __name__ == "__main__":` means "only when this file is run directly, not
when imported".

## 2. `models.py`

```python
@dataclass
class Media:
    title: str
```

- `@dataclass` writes `__init__` (and a readable print form) for us.
- `title: str` declares a field. The type is a hint, not a check.

`class Movie(Media):` means Movie **inherits** Media's fields and adds its own.
In `Song`, `album: str | None = None` means text or nothing, default nothing.
Fields with defaults must come last.

## 3. `factory.py`

`NUMBER_FIELDS` and `OPTIONAL_FIELDS` are lists of field names with special
rules.

```python
def clean_details(details):
    cleaned = {}                                  # new empty dictionary
    for name, value in details.items():           # each field
        text = str(value or "").strip()           # as text, no outer spaces
        if name in NUMBER_FIELDS:
            if not text.isdecimal() or int(text) == 0:
                raise ValueError(...)             # rejects "abc", "-5", "0", ""
            cleaned[name] = int(text)
        else:
            if not text and name not in OPTIONAL_FIELDS:
                raise ValueError(...)             # required text is empty
            cleaned[name] = text
    return cleaned
```

`value or ""` turns `None` into `""`.

`create_media(media_type, details)` is the **factory**: an `if` for each type
returns `Movie`, `WebShow` or `Song`. `**clean_details(details)` passes the
dictionary as named arguments. An unknown type raises `ValueError`.

## 4. `operations.py`

Imports: the connection, the factory, the notify function and three cache
functions.

Almost every function has this shape, so explain it once:

```python
connection = get_connection()
try:
    result = connection.execute(SQL, values)
    connection.commit()          # only when data changes
    return ...
finally:
    connection.close()           # runs even after return or an error
```

`?` in the SQL is filled safely from `values`. `fetchone()` gives one row or
`None`; `fetchall()` gives a list of rows.

### Users

- `add_user`: `.strip()` removes outer spaces; empty name or an email without
  `@` raises `ValueError`; then `INSERT`. Returns `cursor.lastrowid`, the new ID.
- `get_user`: one row by ID, or `None`.
- `list_users`: `LEFT JOIN` plus `COUNT` and `GROUP BY` to give each user's
  review count, including zero.

### Media

`add_media`:

1. `create_media` checks the input and builds the object.
2. `SELECT` looks for the same title (ignoring case), type and year. If found,
   raise `ValueError`.
3. `INSERT INTO media`, then `media_id = cursor.lastrowid`.
4. `if / elif / else` inserts into `movies`, `web_shows` or `songs`.
5. `commit()`. On error, `rollback()` removes the half-done work.

- `get_media`: reads the `media` row; `media[2]` is the third column,
  `media_type`; then reads the matching type table. Returns both.
- `list_media`: all rows, `ORDER BY title`.
- `search_media`: `LIKE` with `%title%`, meaning "contains".

### Reviews

`add_review(user_id, media_id, rating, review_text="")`:

```python
cursor = connection.execute("INSERT INTO reviews ...", (...))
review_id = cursor.lastrowid
notify_new_review(connection, review_id, media_id, user_id)  # save alerts
connection.commit()                       # review and alerts together
clear_cached_reviews(media_id)            # old cached list is now wrong
return review_id
```

`except Exception: connection.rollback(); raise` cancels both on any error.

- `update_review`: `UPDATE ... SET` for that user and media, sets `updated_at`.
  `rowcount` is the number of rows changed; clear the cache only if above 0.
- `get_media_reviews`: ask the cache. `is not None` means "found", so convert
  each list back to a tuple and return. Otherwise query with a `JOIN`, save with
  `cache_reviews`, and return.
- `get_top_rated_media`: `AVG`, `COUNT`, `GROUP BY`, `ORDER BY ... DESC`.

### Favourites and recommendations

- `add_favourite`: `INSERT OR IGNORE`; returns 1 if added, 0 if already there.
- `remove_favourite`: `DELETE`; returns the number removed.
- `get_favourites`: `JOIN` with `media` to get titles.
- `get_recommendations`: see
  [06](06_favourites_and_recommendation_engine.md). `user_id` is passed twice
  because there are two `?`.

## 5. `cache.py`

`get_redis_connection()` describes the server: `localhost`, port `6379`,
database `0`; `decode_responses=True` gives text instead of bytes; the timeouts
are 2 seconds. It connects only when a command is sent, which is inside the
`try` blocks.

- `get_cached_reviews`: `get("reviews:<id>")`. If there is text, print the
  cache message and `json.loads` it. Otherwise, or on a Redis error, return
  `None`.
- `cache_reviews`: `set(key, json.dumps(reviews), ex=300)`; `ex` is the TTL.
- `clear_cached_reviews`: `delete(key)`.

## 6. `notifications.py`

```python
class UserObserver:
    def __init__(self, user_id):      # runs when the object is created
        self.user_id = user_id        # self = this object
    def update(self, connection, review_id):
        connection.execute("INSERT INTO notifications ...")
```

```python
class ReviewSubject:
    def __init__(self):
        self.observers = []                      # empty list
    def subscribe(self, observer):
        self.observers.append(observer)
    def notify(self, connection, review_id):
        for observer in self.observers:
            observer.update(connection, review_id)
```

`notify_new_review`: select users who favourited the media, excluding the
reviewer (`!=`). Create the subject, subscribe one observer per user, call
`notify`. It does not commit; `add_review` does.

`show_unread(condition, value)`:

- The `SELECT` joins `notifications` to `reviews`, `users` and `media`, keeping
  unread rows matching the condition.
- The condition is put in with an f-string. This is safe because only this file
  supplies it; the user's value still goes through `?`.
- For each alert: print it, then `UPDATE ... SET is_read = 1`.
- `commit()` and return how many there were.

`check_notifications` filters by media and prints "No new notifications." if
there are none. `show_user_notifications` filters by user and stays silent.

## 7. `media_review.py`

### Imports

`argparse` reads commands, `csv` reads files, `sqlite3` for its error type,
`sys` to exit, `threading` for the thread name, `ThreadPoolExecutor` for threads.

### Helpers

- `to_int`: `int(value)`, turning a failure into a clear `ValueError`.
- `friendly_error`: looks for a word in the database's error text and returns a
  readable sentence.
- `get_user_id`: if no ID was given, `input()` asks for it. If the user does not
  exist, raise. Otherwise show their alerts and return the ID.

### Command functions

Each calls one operation and prints the result: "if the list is empty, say so;
otherwise loop and print". `COMMON_FIELDS` and `TYPE_FIELDS` list the questions
for `add_media`, which collects the answers into a dictionary.

### Bulk review

`process_review_row` (runs in a thread):

1. `threading.current_thread().name`: which worker this is.
2. `None in row`: the CSV line had more values than columns.
3. `to_int` the numbers; `row.get("comment") or ""` handles a missing comment.
4. `add_review`. Return `(True, message)`, or `(False, message)` on error.

`read_review_file`: `with open(...)` closes the file automatically;
`utf-8-sig` handles Excel files; `DictReader` gives each row as a dictionary;
check the two required columns; return `(line number, row)` pairs.

`remove_repeated_media`: a `set` remembers media IDs already seen; `continue`
skips to the next row.

`bulk_review`:

```python
with ThreadPoolExecutor(max_workers=5, thread_name_prefix="worker") as executor:
    futures = [
        executor.submit(process_review_row, line_number, row, user_id)
        for line_number, row in unique_rows
    ]
    for future in futures:
        success, message = future.result()    # wait for this job
```

The part in `[...]` is a **list comprehension**: a short loop that builds a list.

### Arguments

`build_parser`:

- `add_mutually_exclusive_group()`: only one command at a time.
- `action="store_true"`: a switch with no value.
- `nargs=3`: takes three values, as a list.
- `type=int`: converts, or shows an error.
- `choices`: only these values are allowed.
- `metavar`: the name shown in `--help`.
- `--update-review` is read as `args.update_review`.

`run_command`: one `elif` per command. `is not None` is used for numbers because
`0` would otherwise count as "not given".

`main`: build the parser, read arguments, create tables, then run inside
`try`. Each `except` prints a message and `sys.exit(1)` reports failure.

## 8. `seed_media.py`

`SAMPLE_MEDIA` is a list of `(type, details)` pairs. The loop calls `add_media`;
a `ValueError` (already added) is printed as "Skipped", so running it twice is
safe.

## 9. `tests/conftest.py`

`@pytest.fixture` marks setup code. `monkeypatch.setattr` swaps the database
path and the cache functions for the length of one test. `lambda x: None` is a
tiny function that does nothing.
