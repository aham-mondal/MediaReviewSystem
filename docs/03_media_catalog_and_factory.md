# Media Catalog and Factory Pattern

## 1. Three types of media

| Shared by all | Movie | Web show | Song |
|---|---|---|---|
| title, genre, release_year, description | director, runtime_minutes | creator, seasons, episodes | artist, album, duration_seconds |

## 2. Database design

Shared columns are in `media`. Each type has its own extra table with the same
`media_id`.

```text
media:   1 | Interstellar | movie | Sci-Fi | 2014
movies:  1 | Christopher Nolan | 169
```

Why not one big table? Most columns would be empty (a song has no director).

## 3. Classes

`models.py` has a base class `Media` and three child classes. This is
**inheritance**: the children get the shared fields without repeating them.

`@dataclass` writes the `__init__` method for us. It does **not** check types:
`runtime_minutes: int` is only a hint. That is why the factory checks values.

## 4. Factory Pattern

**Problem:** three types need three different classes.
**Solution:** one function decides which class to create.

```text
create_media("movie", details)
        │
        ▼
  clean_details()  ── checks values, turns "169" into 169
        │
        ├── "movie"    → Movie(...)
        ├── "web_show" → WebShow(...)
        ├── "song"     → Song(...)
        └── other      → ValueError
```

Benefit: the decision is in one place. To add a "podcast" type you would add a
class, a branch in the factory, a table, a branch in `add_media`, its questions
in `TYPE_FIELDS`, and update the `CHECK` on `media_type`.

The factory only **creates objects**. It does not touch the database.

## 5. Adding media

```text
--add-media movie
   → the CLI asks for each field
   → operations.add_media()
        1. factory builds and checks the object
        2. stop if the same title, type and year already exists
        3. INSERT into media
        4. INSERT into movies using the new media_id
        5. commit both together
```

If step 4 fails, `rollback()` cancels step 3, so there is never a movie with
no movie details.

`seed_media.py` uses the same function to load six sample items, so the factory
runs there too.

## 6. Viewing and searching

- `--list`: all media, ordered by title.
- `--search inter`: `title LIKE '%inter%'`. `%` means "any text", and `LIKE`
  ignores upper and lower case for English letters.

## 7. Questions you may be asked

**Where is the Factory Pattern?** `create_media()` in `factory.py`.

**Is it a class?** No, a simple function is enough.

**Why check values in the factory?** Every new media item passes through it, so
no bad object reaches the database.

**What does `**details` do?** It turns a dictionary into named arguments:
`Movie(**{"title": "X"})` is the same as `Movie(title="X")`.

**Limitations?** Genre is plain text, so "Sci-Fi" and "Science Fiction" are
different. There is no edit or delete command for media. The duplicate check is
done in Python, so two people adding the same title at the exact same moment
could both succeed.
