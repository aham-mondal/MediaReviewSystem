# Testing

## 1. Why test?

To check automatically that the code does what it should, and that a change
does not break something else.

```powershell
uv run pytest        # all tests
uv run pytest -v     # show each test name
uv run pytest tests/test_cache.py
```

There are **62 tests**.

| File | Tests | Checks |
|---|---|---|
| `test_users.py` | 8 | register, find, list, duplicates, bad input |
| `test_media.py` | 13 | each media type, search, list, bad values, duplicates |
| `test_reviews.py` | 15 | add, update, rules, top-rated, favourites, threads |
| `test_bulk_review.py` | 5 | CSV import and bad rows |
| `test_notifications.py` | 5 | who is alerted, shown once, rollback |
| `test_recommendations.py` | 4 | genre rules |
| `test_cache.py` | 4 | store, read, delete, Redis down |
| `test_cli.py` | 8 | typed commands and error messages |

## 2. Words to know

| Word | Meaning |
|---|---|
| `assert` | "this must be true, or the test fails" |
| Fixture | setup that tests can reuse |
| `tmp_path` | pytest gives a temporary folder |
| `monkeypatch` | replace something only during one test |
| `capsys` | capture what was printed |
| `pytest.raises` | the code must raise this error |
| `parametrize` | run one test with several values |

## 3. The shared fixture

`test_db` in `conftest.py`:

1. Points the database at a temporary file, so real data is safe.
2. Replaces the cache functions with ones that do nothing, so Redis is not
   needed.
3. Creates the tables.

## 4. Testing Redis without Redis

`test_cache.py` uses `FakeRedis`, a small class with `get`, `set` and `delete`
that stores values in a dictionary. `BrokenRedis` raises a connection error to
imitate a server that is off.

## 5. Questions you may be asked

**Unit or integration test?** A unit test checks one small part (cache tests).
An integration test checks parts working together (a review test uses Python
and SQLite).

**Why a temporary database?** Tests do not change real data and do not depend
on each other.

**What is not tested?** A real Redis server and several separate terminals.
Both are shown in the demo.

**Do passing tests mean no bugs?** No. They only cover the cases written.
