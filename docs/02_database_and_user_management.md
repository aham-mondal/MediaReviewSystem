# Database and User Management

## 1. Basic words

| Word | Meaning |
|---|---|
| Table | Data in rows and columns |
| Row | One record, for example one user |
| Primary key | A column that identifies each row |
| Foreign key | A column that points to a row in another table |
| Constraint | A rule the database enforces |
| Query | A question or instruction written in SQL |

## 2. The eight tables

```text
users ──< reviews >── media ──< movies / web_shows / songs (one each)
  │          │          │
  └──< favourites >─────┘
  │          │
  └──< notifications >── (points to reviews)
```

`──<` means "one to many": one user can have many reviews.

| Table | Important columns | Rules |
|---|---|---|
| `users` | user_id, username, email | username and email are unique |
| `media` | media_id, title, media_type, genre, release_year, description | type must be movie, web_show or song |
| `movies` | media_id, director, runtime_minutes | |
| `web_shows` | media_id, creator, seasons, episodes | |
| `songs` | media_id, artist, album, duration_seconds | |
| `reviews` | review_id, user_id, media_id, rating, review_text, created_at, updated_at | rating 1 to 5; one review per user per media |
| `favourites` | favourite_id, user_id, media_id | no repeated pair |
| `notifications` | notification_id, user_id, review_id, is_read | no repeated pair |

## 3. Important SQL ideas

- `PRIMARY KEY`: SQLite fills in the ID number for you.
- `NOT NULL`: the value is required.
- `UNIQUE(user_id, media_id)`: the **pair** must be unique. User 1 can review
  many media, and media 1 can have many reviewers, but user 1 cannot review
  media 1 twice.
- `CHECK(rating BETWEEN 1 AND 5)`: rejects other numbers.
- `ON DELETE CASCADE`: if a user is deleted, their reviews are deleted too.
  (The app has no delete command; this only protects the data.)
- `PRAGMA foreign_keys = ON`: SQLite ignores foreign keys unless every
  connection switches them on.
- `CREATE TABLE IF NOT EXISTS`: safe to run every time. It does **not** change
  a table that already exists.

## 4. How every database function works

```python
connection = get_connection()   # open the database
try:
    connection.execute(sql, values)
    connection.commit()         # save
finally:
    connection.close()          # always close, even after an error
```

## 5. SQL injection

Never build SQL by joining strings with user input. Use `?`:

```python
connection.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
```

The database treats the value only as data, never as SQL. The comma in
`(user_id,)` makes it a tuple with one item.

## 6. User management

- **Add:** `--register alice alice@example.com`. The name must not be empty and
  the email must contain `@`. The database rejects a repeated name or email.
- **Track:** `--users` lists every user with their number of reviews.
- **Identify:** commands that need a user take `--user-id`, or ask for the ID.

`--users` uses a `LEFT JOIN`, which keeps users who have **no** reviews (a
normal `JOIN` would hide them):

```sql
SELECT users.user_id, users.username, COUNT(reviews.review_id)
FROM users
LEFT JOIN reviews ON reviews.user_id = users.user_id
GROUP BY users.user_id
ORDER BY users.user_id
```

## 7. Questions you may be asked

**Why SQLite?** It needs no server, is built into Python, and supports SQL,
foreign keys and transactions.

**Where is the data?** `data/media_reviews.db`. The path is worked out from the
location of `database.py`, so it works from any folder.

**Why have the database enforce uniqueness?** Two programs could both check
"is this name free?" at the same moment and both insert it. The database
constraint cannot be bypassed that way.

**Is the email check complete?** No. It only looks for `@`.

**Is there a password?** No. Login is a bonus feature that was not built.
