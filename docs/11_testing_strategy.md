# Testing Strategy

## 1. Introduction

Testing verifies that the Media Review System behaves as expected and that changes do not break existing functionality.

Our project uses **pytest** to test Python functions and their interaction with the SQLite database.

The current test suite covers:

- User registration and retrieval.
- Media creation and retrieval.
- Review submission and updates.
- Duplicate review prevention.
- Rating validation.
- Favourites.
- Recommendations and notifications.
- Concurrent review submissions.

The tests use a temporary SQLite database instead of the application's actual database.

## 2. What Is Software Testing?

Software testing is the process of executing software with selected inputs and checking whether the actual results match the expected results.

Consider a function that registers a user.

Expected behaviour:

1. A new username and email are accepted.
2. The user is inserted into the database.
3. The function returns the new user's ID.

Unexpected behaviour could include accepting duplicate usernames or failing to save a valid user.

Testing helps detect these problems before the application is used.

### 2.1 Why testing matters

Testing helps us:

- Detect defects early.
- Verify business rules.
- Prevent regressions.
- Check database constraints.
- Verify that different modules work together.
- Make changes with greater confidence.

A program running without an error does not necessarily mean that it is correct.

## 3. Types of Testing

### 3.1 Unit testing

Unit testing checks a small part of an application independently.

Example:

Testing whether `add_user()` correctly inserts a user.

### 3.2 Integration testing

Integration testing checks whether multiple components work together.

Example:

Testing whether:

1. `add_review()` inserts a review into SQLite.
2. The operation commits successfully.
3. The Redis cache is invalidated.

### 3.3 System testing

System testing checks the complete application as a working system.

For example, running the CLI to register a user, submit a review, and retrieve reviews.

### 3.4 Acceptance testing

Acceptance testing checks whether the application satisfies its intended requirements.

For example, verifying that a user can browse media, submit reviews, and view recommendations.

### 3.5 Testing in this project

Our current pytest suite mainly contains function-level and database-backed tests. Some tests also verify integration between project components.

We should not describe the entire project as having a complete automated end-to-end test suite.

## 4. Testing Pyramid

The testing pyramid is a model that explains how automated tests are commonly distributed.

```text
             /\
            /  \
           / E2E\
          /------\
         /Integration\
        /------------\
       /  Unit Tests  \
      /________________\
```

- **Unit tests:** Many small, fast tests.
- **Integration tests:** Fewer tests checking interactions.
- **End-to-end tests:** A smaller number of tests checking complete user workflows.

Our current project focuses on the first two levels.

## 5. Testing Tools

### 5.1 pytest

pytest is a Python testing framework.

It provides:

- Automatic test discovery.
- Assertions.
- Fixtures.
- Exception testing.
- Test parametrization.
- Test output and reporting.

### 5.2 Installation

The project uses `uv` for dependency management.

pytest is included as a development dependency.

To run it:

```powershell
uv run pytest
```

### 5.3 Running tests

Run all tests:

```powershell
uv run pytest
```

Run with detailed test names:

```powershell
uv run pytest -v
```

Run one file:

```powershell
uv run pytest tests/test_users.py
```

Run one test function:

```powershell
uv run pytest tests/test_users.py::test_add_user
```

Stop after the first failure:

```powershell
uv run pytest -x
```

Show print statements:

```powershell
uv run pytest -s
```

## 6. Test Discovery

pytest automatically discovers test files and functions using naming conventions.

Our structure:

```text
tests/
├── conftest.py
├── test_users.py
├── test_media.py
└── test_reviews.py
```

Common conventions:

- Test files start with `test_`.
- Test functions start with `test_`.
- Test classes start with `Test`.

Example:

```python
def test_add_user():
    ...
```

A function named `add_user_test()` will not be discovered automatically under the usual pytest naming rules.

## 7. Assertions

An assertion checks whether a condition is true.

Example:

```python
result = 10

assert result == 10
```

If the condition is false, pytest reports a failure.

### 7.1 Common assertions

```python
assert result == expected
assert result != unexpected
assert result is None
assert result is not None
assert len(result) == 3
assert "movie" in media_types
```

### 7.2 Testing behaviour

Tests should focus on observable behaviour.

For example, when testing user registration, verify that the returned ID is valid and that the user can be retrieved.

Avoid testing irrelevant implementation details such as the exact local variable names used inside a function.

## 8. Fixtures

A fixture provides reusable setup for tests.

Without fixtures, every test might need to create its own database, tables, and test data.

This leads to repeated setup code.

pytest fixtures help avoid that repetition.

### 8.1 The project's database fixture

The project uses a `test_db` fixture in `tests/conftest.py`.

Its responsibilities are:

1. Create a temporary database path.
2. Replace the application's database path with the temporary path.
3. Prevent tests from using the real Redis cache.
4. Initialize the temporary database.
5. Provide the database path to the test.

The fixture uses pytest's `tmp_path` and `monkeypatch`.

### 8.2 Understanding `tmp_path`

`tmp_path` is a built-in pytest fixture.

It provides a temporary directory for a test.

Example:

```python
def test_example(tmp_path):
    file_path = tmp_path / "example.txt"

    file_path.write_text("Hello")

    assert file_path.read_text() == "Hello"
```

This avoids creating test files in the project directory.

### 8.3 Understanding `monkeypatch`

`monkeypatch` temporarily changes an object or attribute during a test.

Our project uses it to replace the production database path.

Conceptually:

```python
monkeypatch.setattr(database, "DB_PATH", test_db_path)
```

This means that calls to the database module's `DB_PATH` use the temporary test path.

The fixture also replaces the Redis functions used by the operations module with harmless test functions.

Conceptually:

```python
monkeypatch.setattr(
    operations,
    "get_cached_reviews",
    lambda media_id: None
)
```

This prevents normal tests from reading the real Redis cache.

### 8.4 Why isolate the database?

Suppose a test inserts a user named `test_user` into the actual project database.

If that test runs repeatedly, it might fail because the username already exists.

It could also modify data used by manual testing.

A temporary database prevents this kind of interference.

**Important:** The temporary database is separate from `data/media_reviews.db`. Test data should not be confused with actual application data.

## 9. Testing User Management

User-related tests are located in:

```text
tests/test_users.py
```

The tests cover adding and retrieving users, missing users, and duplicate values.

### 9.1 Successful user registration

Expected behaviour:

- A new user is inserted.
- The returned ID is valid.
- The user can be retrieved.

Example test concept:

```python
def test_add_user(test_db):
    user_id = operations.add_user(
        "test_user",
        "test@example.com"
    )

    assert user_id is not None

    user = operations.get_user(user_id)

    assert user is not None
    assert user[1] == "test_user"
```

The exact tuple positions depend on the selected database columns.

### 9.2 Retrieving a missing user

A nonexistent ID should return `None`.

```python
user = operations.get_user(9999)

assert user is None
```

### 9.3 Duplicate username

The username column has a UNIQUE constraint.

Trying to insert another user with an existing username should fail.

### 9.4 Duplicate email

The email column also has a UNIQUE constraint.

The database prevents duplicate email values.

### 9.5 What these tests verify

They verify that the user-management functions and database uniqueness constraints behave correctly.

They do not establish that the application has a complete authentication system.

## 10. Testing Media Management

Media tests are located in:

```text
tests/test_media.py
```

The tests cover:

- Movie creation.
- Web-show creation.
- Song creation.
- Listing media.
- Searching by title.
- Retrieving missing media.
- Invalid media types.

### 10.1 Movie creation

A movie contains common media information and movie-specific information.

Example:

```python
details = {
    "title": "Test Movie",
    "genre": "Sci-Fi",
    "release_year": 2025,
    "description": "A test movie",
    "director": "Test Director",
    "runtime_minutes": 120
}
```

The test checks whether the movie can be created and stored.

### 10.2 Web-show creation

A web show includes:

- Creator.
- Number of seasons.
- Number of episodes.

The test checks that the correct subtype information is stored.

### 10.3 Song creation

A song includes:

- Artist.
- Duration.
- Optional album.

The test checks that song-specific information is stored correctly.

### 10.4 Invalid media type

The Factory supports:

- `movie`
- `web_show`
- `song`

An unsupported media type should raise a `ValueError`.

This verifies that the Factory rejects unsupported types.

### 10.5 Media retrieval

The tests also check listing, searching, and retrieving media records.

A search for an existing title should return matching records.

A search for a nonexistent title should return an empty result.

## 11. Testing Review Management

Review tests are located in:

```text
tests/test_reviews.py
```

Review testing is important because reviews involve users, media, ratings, database constraints, and cache invalidation.

### 11.1 Successful review submission

A valid review should be inserted successfully.

Example:

```python
review_id = operations.add_review(
    user_id,
    media_id,
    5,
    "Excellent movie"
)

assert review_id is not None
```

### 11.2 Optional review comment

The review text has a default empty string.

A review can therefore be submitted without a comment.

### 11.3 Duplicate review prevention

The database has a UNIQUE constraint on:

```sql
UNIQUE(user_id, media_id)
```

This ensures that one user cannot create multiple review records for the same media item.

A duplicate submission should fail.

The database constraint is important even if the application performs other checks because two requests could arrive close together.

### 11.4 Invalid ratings

Ratings must be between 1 and 5.

Examples of invalid ratings:

```text
0
-1
6
```

The tests verify that invalid ratings are rejected.

### 11.5 Nonexistent user and media

A review should not reference a user or media item that does not exist.

Foreign-key constraints protect these relationships.

### 11.6 Updating reviews

The tests verify that an existing review can be updated.

They also check that updating a review that does not exist does not report a successful update.

### 11.7 Top-rated media

The tests verify that the top-rated media query returns results based on average review ratings.

The current query groups by media ID, so two media records with the same title can appear separately.

## 12. Testing Favourites

Favourite-related tests are also in:

```text
tests/test_reviews.py
```

The current test suite checks adding and removing favourites.

### 12.1 Adding a favourite

The application uses:

```sql
INSERT OR IGNORE
```

This avoids inserting a duplicate favourite when the same user favourites the same media more than once.

### 12.2 Removing a favourite

The removal function deletes the relationship between the user and the media item.

The test verifies that the operation affects the expected record.

### 12.3 Important distinction

A favourite is not the same as a review.

- A review records a user's rating and comment.
- A favourite records that the user wants to save a media item.

## 13. Testing Recommendations

The recommendation function uses the user's highly rated media genres.

Its current logic:

1. Find genres of media the user rated 4 or higher.
2. Find other media belonging to those genres.
3. Exclude media the user has already reviewed.

The current tests verify the recommendation behaviour implemented in the project.

Important limitations:

- Favourites are not used to calculate recommendations.
- The system does not implement collaborative filtering.
- There is no machine-learning recommendation model.
- A user without qualifying reviews may receive no recommendations.

Tests should reflect implemented behaviour rather than hypothetical recommendation features.

## 14. Testing Notifications

Notification tests verify the current Observer-based notification behaviour.

The system checks whether other users have reviewed media that a user has favourited.

The reviewer is excluded from receiving a notification about their own review.

The tests cover notification behaviour through the current implementation.

### 14.1 Current limitations

The notification system does not persist notifications in a separate database table.

It does not track read or unread status.

Repeated notification checks can print the same notification again.

Tests should not claim to verify notification history or read-state management because those features are not implemented.

## 15. Testing Redis Caching

The project uses Redis to cache media reviews.

The normal pytest fixture replaces the Redis functions used by the operations module so that tests do not depend on the real Redis server.

This is important because automated tests should remain reliable even when Redis is not running.

### 15.1 Why isolate Redis?

The application uses Redis database 0 for its actual cache.

If automated tests wrote test reviews into the same Redis keys, they could interfere with manual application data.

For example:

```text
reviews:1
```

is the cache key for reviews belonging to media ID 1.

A test using the same key could overwrite cached production results.

### 15.2 What has been verified manually?

Redis integration has also been tested manually.

The following behaviours were verified:

1. A cache miss retrieves reviews from SQLite.
2. Retrieved reviews are stored in Redis.
3. A subsequent read can use cached data.
4. Adding a review invalidates the relevant cache key.
5. Updating a review invalidates the relevant cache key.
6. If Redis is unavailable, the application falls back to SQLite.

### 15.3 Important distinction

Manual Redis integration verification is not the same as a dedicated automated Redis integration test suite.

The normal pytest suite isolates Redis rather than requiring a running Redis container.

## 16. Testing Concurrent Review Submissions

The project includes a test for concurrent review submissions.

The test submits reviews from multiple users for the same media item.

Each operation obtains its own SQLite connection.

The test verifies that the submissions complete and that the expected reviews are stored.

### 16.1 Why test concurrency?

Multiple users may submit reviews around the same time.

Without appropriate database constraints and transaction handling, concurrent operations can cause unexpected results.

### 16.2 SQLite write behaviour

SQLite supports multiple readers but serializes write transactions.

Therefore, using multiple Python threads does not mean that SQLite performs multiple writes simultaneously.

The concurrency test verifies the application's behaviour under concurrent submission attempts. It does not prove that SQLite supports simultaneous writers.

### 16.3 Important limitation

The existing concurrency test does not establish that every possible race condition has been tested.

For example, a dedicated test for two simultaneous submissions by the same user for the same media item would provide additional coverage.

## 17. Testing Transactions and Error Handling

Transactions are important when one operation performs multiple database changes.

For example, adding media involves:

1. Inserting the common record into `media`.
2. Inserting the subtype record into `movies`, `web_shows`, or `songs`.
3. Committing the transaction.

If the subtype insertion fails, the operation should roll back so that an incomplete media record is not left behind.

The implementation uses `try`, `except`, `commit()`, and `rollback()`.

Testing transaction behaviour should verify both successful completion and failure handling.

The current suite exercises database operations and failure cases, but it should not be described as exhaustive testing of every possible transaction failure.

## 18. Test Isolation and Data Management

Test isolation means that one test should not affect another test.

Our project achieves this primarily through temporary SQLite databases.

### 18.1 Why not use the production database?

Using the real database in automated tests can:

- Insert unwanted records.
- Delete existing records.
- Cause duplicate-value failures.
- Make results depend on previous test runs.
- Interfere with manual application usage.

### 18.2 Temporary database

The test fixture redirects database operations to a temporary file.

When the test environment is cleaned up, the temporary directory is removed by pytest's temporary-path handling.

### 18.3 Avoid shared state

Tests should not depend on records created by another test.

For example, a review test should create the user and media it needs in its own test setup.

### 18.4 Deterministic tests

A deterministic test produces predictable results when run repeatedly under the same conditions.

Tests should avoid depending on:

- Existing production records.
- Network availability.
- A running Redis server, unless explicitly testing Redis integration.
- Random values without controlled expectations.
- The order in which unrelated tests execute.

## 19. Code Coverage

Code coverage measures how much of the application's code is executed while tests run.

Common forms include:

- **Line coverage:** Which lines were executed?
- **Branch coverage:** Which conditional paths were executed?
- **Function coverage:** Which functions were called?

Coverage can be measured using the `pytest-cov` plugin.

Example command, if the plugin is installed:

```powershell
uv run pytest --cov=mediareviewsystem --cov-report=term-missing
```

A coverage report can show which lines were not executed.

### 19.1 Does 100% coverage mean no bugs?

No.

A test can execute a line without verifying that its result is correct.

Coverage measures execution, not correctness.

Good tests should verify meaningful behaviour and edge cases.

## 20. Continuous Integration

Continuous Integration (CI) is the practice of automatically building and testing code when changes are pushed or submitted.

A CI pipeline could:

1. Check out the repository.
2. Set up Python.
3. Install project dependencies.
4. Run pytest.
5. Report success or failure.

The current project has a local pytest test suite. A CI workflow should only be claimed as implemented if a workflow has actually been added and configured.

## 21. Current Test Suite Status

The latest full test run completed successfully.

Command:

```powershell
uv run pytest -v
```

Latest verified result:

```text
collected 27 items

27 passed
```

<badge color="success">27 tests passed</badge>

The test files are:

| File | Main coverage |
|---|---|
| `test_users.py` | User creation, retrieval, missing users, duplicate values |
| `test_media.py` | Movie, web-show, and song creation; listing; searching; invalid type |
| `test_reviews.py` | Reviews, validation, updates, favourites, notifications, concurrency |
| `conftest.py` | Temporary database and test isolation |

The test suite is useful evidence that the implemented functions work for the scenarios covered. It does not prove that every possible input, failure, or concurrency scenario has been tested.

## 22. Additional Tests Worth Adding

The following are recommended improvements, not claims about the current test suite.

| Area | Additional test |
|---|---|
| Users | Empty or whitespace-only username |
| Media | Failure during subtype insertion rolls back parent insertion |
| Reviews | Same-user concurrent duplicate submission |
| Reviews | Review retrieval with no reviews |
| Redis | Dedicated cache hit and miss integration tests |
| Redis | Redis server failure and recovery |
| Notifications | Repeated notification behaviour |
| CSV | Malformed file and partial-success scenarios |
| CLI | Automated argument parsing and command output |
| Database | Explicit foreign-key enforcement test |

These tests can be added as the project grows.

## 23. Interview and Whiteboard Preparation

### Q1. What is software testing?

Software testing checks whether an application behaves according to its expected requirements.

### Q2. What is the difference between unit and integration testing?

Unit testing checks a small component independently. Integration testing checks whether multiple components work correctly together.

### Q3. What is pytest?

pytest is a Python testing framework that provides test discovery, assertions, fixtures, parametrization, and detailed reports.

### Q4. What is a fixture?

A fixture provides reusable setup or resources for tests.

Our `test_db` fixture prepares a temporary SQLite database.

### Q5. Why use a temporary database?

It prevents automated tests from modifying actual application data and makes test results more predictable.

### Q6. What is monkeypatch?

`monkeypatch` temporarily replaces an attribute or behaviour during a test.

We use it to redirect the database path and isolate Redis calls.

### Q7. What is a regression test?

A regression test checks that previously working functionality continues to work after code changes.

### Q8. What is code coverage?

Code coverage measures how much code is executed while tests run. It does not guarantee that the executed code is correct.

### Q9. Why should tests be independent?

Independent tests do not rely on the execution order or results of other tests. This makes them easier to repeat and debug.

### Q10. Why should tests not use the production database?

They could modify real data, create duplicates, and make tests dependent on previous runs.

### Q11. How does this project isolate Redis?

The pytest fixture replaces the Redis functions used by the operations module, preventing ordinary tests from accessing the real cache.

### Q12. Does the concurrency test prove SQLite supports simultaneous writes?

No. SQLite serializes write transactions. The test checks the application's behaviour when multiple review submissions are attempted concurrently.

### Q13. Does 100% test coverage mean an application has no bugs?

No. Coverage measures code execution, not the quality or completeness of assertions.

### Q14. What is the difference between manual and automated testing?

Manual testing is performed by a person executing operations and checking results. Automated testing uses code to execute scenarios and verify expected outcomes.

### Q15. What does 27 passed mean?

It means pytest successfully executed all 27 collected tests without reporting a failure or error in that run.

## 24. Whiteboard Exercise

**Scenario:** You need to test the review submission feature.

Explain how you would test it.

A good answer should cover:

1. Create a temporary database.
2. Register a test user.
3. Create a test media record.
4. Submit a valid review.
5. Verify that the review was stored.
6. Attempt to submit a duplicate review.
7. Verify that the duplicate is rejected.
8. Try invalid ratings.
9. Try nonexistent user and media IDs.
10. Update an existing review.
11. Verify that cache invalidation occurs through an appropriate integration test.

**Follow-up question:** What happens if the application uses the real database during testing?

Expected answer: Test records can contaminate actual data, tests may become order-dependent, and existing application records could be changed or deleted.

## 25. Final Summary

The Media Review System uses pytest to verify its core functionality.

The current implementation includes:

- User-management tests.
- Media-management tests.
- Review-management tests.
- Favourite tests.
- Notification tests.
- Concurrent review submission tests.
- Temporary SQLite database isolation.
- Redis isolation during the normal automated test suite.

The latest verified test run completed with 27 passing tests.

Testing is not just about making the test suite pass. It is about verifying expected behaviour, identifying edge cases, protecting existing functionality, and building confidence in future changes.