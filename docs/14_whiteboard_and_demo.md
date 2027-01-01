# Whiteboard and Demo Guide

## Part A: Whiteboard

### 30-second introduction

"This is a command-line media review system in Python. Users review movies, web
shows and songs. SQLite stores the data, Redis caches review lists, a thread
pool imports reviews from CSV, a Factory creates the media objects, and the
Observer Pattern alerts users who favourited a media item."

### Drawing 1: architecture

```text
User → media_review.py → operations.py → SQLite
                              ├→ factory.py → models.py
                              ├→ cache.py → Redis
                              └→ notifications.py
```

Say: "Each box has one job. The CLI talks to the user, operations does the
work."

### Drawing 2: tables

```text
users ─< reviews >─ media ─ movies / web_shows / songs
users ─< favourites >─ media
users ─< notifications >─ reviews
```

Say: "A user and media have a many-to-many relationship through reviews."

### Drawing 3: add a review

```text
insert review → save alerts → commit → delete Redis key
```

### Drawing 4: read reviews

```text
Redis? ─yes→ return
   └─no→ SQLite → save in Redis (300 s) → return
```

### Drawing 5: Observer

```text
ReviewSubject ── notify() ──► UserObserver(Alice).update()
                         └──► UserObserver(Carol).update()
```

### Drawing 6: Factory

```text
create_media(type) ─► Movie | WebShow | Song
```

Practise each drawing without looking, saying one sentence per arrow.

## Part B: Live demo

### Before you start (PowerShell, in the project folder)

```powershell
uv sync
.venv\Scripts\activate
docker start media-review-redis
```

For a clean demo, set your old database aside (skip if there is none):

```powershell
Rename-Item data\media_reviews.db media_reviews_old.db
python seed_media.py
```

IDs in the steps below assume a clean database. Wait 5 minutes after earlier
use, so that no old reviews remain in Redis.

### Steps

| # | Command | Say |
|---|---|---|
| 1 | `python media_review.py --list` | "All media from SQLite." |
| 2 | `python media_review.py --register alice alice@example.com` | "Alice is user 1." |
| 3 | `python media_review.py --register bob bob@example.com` | "Bob is user 2." |
| 4 | `python media_review.py --favourite 1 --user-id 1` | "Alice follows Interstellar." |
| 5 | `python media_review.py --review 1 5 "Excellent movie"` then type `2` | "No ID given, so it asks. Bob reviews." |
| 6 | `python media_review.py --notification 1` | "Observer Pattern alerted Alice." |
| 7 | `python media_review.py --reviews 1` | "First read: from SQLite." |
| 8 | `python media_review.py --reviews 1` | "Second read: Redis cache." |
| 9 | `python media_review.py --update-review 1 4 "Still good" --user-id 2` then `--reviews 1` | "Update cleared the cache." |
| 10 | `python media_review.py --recommend 2` | "Bob liked Sci-Fi, so he gets Sci-Fi." |
| 11 | `python media_review.py --bulk-review reviews.csv --user-id 1` | "Worker names show the threads." |
| 12 | `python media_review.py --top-rated` | "Average and count." |
| 13 | `python media_review.py --search inter` | "Partial title search." |
| 14 | `python media_review.py --review 2 9 "x" --user-id 2` | "Friendly error, no crash." |
| 15 | `python media_review.py --add-media song` | "The Factory checks and creates it." |
| 16 | `python media_review.py --users` | "Users and their review counts." |

Rehearse the whole list once before the real demo.

### Two terminals (concurrency)

Open two terminals, activate `.venv` in both, and submit at about the same
time:

```powershell
python media_review.py --review 2 5 "From terminal A" --user-id 2
python media_review.py --review 3 4 "From terminal B" --user-id 2
```

Say: "Separate processes, each with its own connection. SQLite makes the writes
take turns."

### Redis switched off

```powershell
docker stop media-review-redis
python media_review.py --reviews 1
docker start media-review-redis
```

Say: "Redis is optional; the app falls back to SQLite."

### Finish

```powershell
uv run pytest
git log --oneline --graph
```

## Part C: Quick questions

| Question | Short answer |
|---|---|
| Why Redis and SQLite? | SQLite keeps data; Redis is a fast temporary copy |
| What is a TTL? | How long a cache entry lives: 300 s |
| What is a transaction? | Changes that all happen or none |
| Do threads write together? | No, SQLite allows one writer |
| What stops duplicate reviews? | `UNIQUE(user_id, media_id)` |
| What stops SQL injection? | `?` parameters |
| Factory or Observer? | Factory creates objects; Observer informs them |
| What is missing? | Login, web page, editing media |
| How would you improve it? | Login, smarter recommendations, split `operations.py` |

If you do not know an answer, say what you do know and where in the code you
would look.
