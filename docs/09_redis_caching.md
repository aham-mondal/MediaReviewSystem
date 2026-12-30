# Redis Caching

## 1. Introduction

Caching is a technique used to improve application performance by temporarily storing frequently accessed data in a faster storage system.

Our Media Review System uses:

- **SQLite** as the permanent database.
- **Redis** as the in-memory cache.
- **Python** to coordinate communication between the application, SQLite, and Redis.

The project currently caches reviews belonging to a particular media item.

The primary objective is to reduce repeated SQLite queries when users request the same media reviews.

Redis is an optional performance component. The application must continue working when Redis is unavailable.

---

## 2. What Is Caching?

Caching means storing a copy of data so that future requests can retrieve it more quickly.

Consider a user requesting reviews for media item `1`.

Without caching:

1. The application receives the request.
2. It queries SQLite.
3. SQLite returns the reviews.
4. The application displays the result.

If the same request happens repeatedly, SQLite is queried repeatedly.

With caching:

1. The application checks Redis.
2. If the requested reviews exist in Redis, it returns them.
3. Otherwise, it queries SQLite.
4. The result is stored in Redis.
5. Future requests can retrieve the cached result.

### 2.1 Why Is Caching Useful?

Caching can:

- Reduce repeated database queries.
- Improve response time for frequently accessed data.
- Reduce database workload.
- Help applications handle repeated read requests.

Caching also introduces additional responsibilities:

- Keeping cached data reasonably fresh.
- Invalidating outdated entries.
- Handling cache failures.
- Managing memory usage.

Caching does not replace a database.

---

## 3. What Is Redis?

Redis is an in-memory data store.

It stores data primarily in RAM, allowing applications to access it quickly.

Redis supports several data structures, including:

- Strings
- Lists
- Sets
- Hashes
- Sorted sets

Our project uses Redis string operations to store JSON representations of review records.

### 3.1 SQLite vs Redis

| Feature | SQLite | Redis |
|---|---|---|
| Primary purpose in our project | Permanent storage | Temporary cache |
| Storage | Database file | Primarily memory |
| Data access | SQL queries | Redis commands |
| Persistence | Stored in database file | Configurable persistence |
| Data structure | Relational tables | Key-value and other structures |
| Project role | Source of truth | Performance optimization |

### 3.2 Why Not Store Everything in Redis?

Redis is not the permanent source of truth for our application.

Our users, media, reviews, and favourites are stored in SQLite.

Redis contains only a temporary copy of selected data.

If Redis is stopped or its cached data disappears, the application can retrieve the original information from SQLite.

This separation makes the application less dependent on Redis.

---

## 4. Cache-Aside Pattern

Our implementation follows the **Cache-Aside Pattern**.

In this pattern, the application manages the cache explicitly.

The application checks the cache before querying the database.

### 4.1 Read Flow

The process is:

1. Receive a request for media reviews.
2. Check Redis for the requested media ID.
3. If the cache contains the reviews, return them.
4. If the cache does not contain them, query SQLite.
5. Store the SQLite result in Redis.
6. Return the result.

### 4.2 Cache Hit

A cache hit occurs when the requested data already exists in Redis.

Example:

```text
Request: Reviews for media ID 1

Redis:
reviews:1 -> Found

Result:
Return cached reviews.
```

SQLite does not need to be queried for this request.

### 4.3 Cache Miss

A cache miss occurs when the requested data does not exist in Redis.

Example:

```text
Request: Reviews for media ID 1

Redis:
reviews:1 -> Not found

SQLite:
Fetch reviews for media ID 1.

Redis:
Store the fetched reviews.

Result:
Return reviews.
```

### 4.4 Why Cache-Aside?

Cache-aside is suitable for our project because:

- The application controls when data enters the cache.
- SQLite remains independent of Redis.
- Cache failures can be handled without stopping the application.
- Only frequently requested information needs to be cached.

---

## 5. What Does Our Project Cache?

Our current implementation caches:

**Reviews for an individual media item.**

For example:

```text
reviews:1
reviews:2
reviews:3
```

Each key represents the reviews associated with one media ID.

We chose reviews because they can be requested repeatedly and are suitable for a read-through cache-aside workflow.

The project does not currently cache:

- Media details.
- Search results.
- Top-rated media.
- Recommendations.
- User details.
- Favourite lists.

These could be considered future improvements, but they are not part of the current implementation.

---

## 6. Redis Key Design

Redis stores data using keys.

A key identifies the value stored in Redis.

Our key format is:

```python
f"reviews:{media_id}"
```

For example:

```text
reviews:1
```

This key identifies the cached reviews for media ID `1`.

### 6.1 Why Use a Prefix?

The prefix `reviews:` identifies the type of cached information.

It makes keys easier to understand and helps avoid collisions with other cache categories.

For example, a future application could use:

```text
reviews:1
media:1
user:1
```

These are different keys even though they contain the same numeric ID.

---

## 7. Serialization and Deserialization

Redis stores the review information as a string.

However, SQLite returns rows as Python tuples.

We need to convert the data before storing it in Redis.

This process is called **serialization**.

The reverse process is called **deserialization**.

### 7.1 Serialization

Our project uses JSON.

Example Python data:

```python
[
    (1, "alice", 5, "Excellent movie"),
    (2, "bob", 4, "A very good movie")
]
```

After JSON serialization:

```json
[
  [1, "alice", 5, "Excellent movie"],
  [2, "bob", 4, "A very good movie"]
]
```

The data becomes a JSON string that Redis can store.

### 7.2 Deserialization

When retrieving cached data, the application uses:

```python
json.loads(cached_reviews)
```

This converts the JSON string into Python lists.

The application then converts the inner lists back into tuples:

```python
reviews = [tuple(review) for review in cached_reviews]
```

This maintains the same return format expected from SQLite's `fetchall()`.

### 7.3 Why JSON?

JSON is suitable because:

- It is human-readable.
- It is supported by Python.
- It handles basic data types.
- It is easy to serialize and deserialize.
- It does not require executing serialized Python objects.

---

## 8. Time To Live (TTL)

TTL stands for **Time To Live**.

It defines how long a cached entry should remain available before Redis automatically expires it.

Our project uses:

```python
ex=300
```

This means the cached entry expires after 300 seconds.

\[
300 \text{ seconds} = 5 \text{ minutes}
\]

### 8.1 Why Use TTL?

Imagine that a review is cached and then the application crashes before the cache is invalidated.

The cache could contain outdated information.

TTL provides an additional protection mechanism.

Even if an invalidation operation is missed, the cached entry eventually expires.

### 8.2 Redis TTL Command

You can inspect a key's remaining lifetime using:

```redis
TTL reviews:1
```

Possible results:

| Result | Meaning |
|---|---|
| Positive number | Remaining lifetime in seconds |
| `-1` | Key exists but has no expiration |
| `-2` | Key does not exist |

Our application sets an expiration when writing review data.

---

## 9. Cache Invalidation

Cache invalidation means removing outdated cached information when the original data changes.

This is important because the cache contains a copy of SQLite data.

If a user submits or updates a review, the cached review list may no longer be correct.

### 9.1 Write-Then-Invalidate

Our project follows this sequence:

1. Update SQLite.
2. Commit the database transaction.
3. Invalidate the corresponding Redis key.

Example:

```text
User submits a review for media ID 1.

SQLite:
Insert review.
Commit transaction.

Redis:
Delete reviews:1.

Next review request:
Redis cache miss.
Fetch updated reviews from SQLite.
Populate Redis again.
```

### 9.2 Why Update SQLite First?

SQLite is the permanent source of truth.

We should not invalidate the cache before knowing whether the database operation succeeded.

If the database operation fails, the existing cached data may still represent the valid database state.

Therefore, the application commits the database operation before invalidating the cache.

### 9.3 When Does Our Project Invalidate the Cache?

| Operation | Cache invalidation |
|---|---|
| Add review | Yes |
| Update review | Yes, when a row was updated |
| Read reviews | No |
| Search media | Not applicable |
| Add favourite | Not applicable |
| Remove favourite | Not applicable |

Our current cache only stores review lists, so favourite operations do not require invalidating these keys.

---

## 10. Redis Failure Handling

Redis is an optional component.

If Redis becomes unavailable, the application should continue working with SQLite.

This is called graceful degradation.

### 10.1 Redis Read Failure

When Redis cannot be reached:

1. The cache read raises a Redis error.
2. The application handles the error.
3. The cache function returns `None`.
4. The review operation fetches data from SQLite.

The user can still retrieve reviews.

### 10.2 Redis Write Failure

If Redis is unavailable while storing reviews:

1. SQLite has already returned the review data.
2. The Redis write fails.
3. The error is handled.
4. The application returns the reviews obtained from SQLite.

The user does not lose the ability to read reviews simply because caching failed.

### 10.3 Redis Invalidation Failure

If Redis is unavailable during invalidation, the application prints a warning.

The database operation has already been committed.

The cached entry may remain outdated until it expires.

Our five-minute TTL limits how long such stale data can remain, assuming Redis continues to retain and expire the key normally.

### 10.4 Connection Timeouts

Our Redis connection uses:

```python
socket_connect_timeout=2,
socket_timeout=2
```

These settings limit how long the application waits for connection establishment and socket operations.

Without timeouts, an unavailable Redis server could cause requests to wait longer than necessary.

---

## 11. Cache Consistency and Stale Data

Cache consistency concerns whether the cached copy matches the original database information.

### 11.1 What Is Stale Data?

Stale data is outdated information.

Example:

```text
SQLite:
Review rating = 5

Redis:
Review rating = 5
```

A user updates the rating:

```text
SQLite:
Review rating = 3
```

If Redis still contains rating `5`, the cache is stale.

### 11.2 How Our Project Reduces Stale Data

Our implementation uses two mechanisms:

1. Explicit invalidation after successful review changes.
2. Automatic expiration after five minutes.

The next read after successful invalidation fetches the updated information from SQLite.

### 11.3 Eventual Consistency

Eventual consistency means that different copies of data may temporarily disagree but are expected to become consistent later.

In our implementation, a failed cache invalidation can temporarily leave old review data in Redis.

When the key expires, a later request fetches fresh data from SQLite and repopulates the cache.

This is a limitation of the current simple cache design.

---

## 12. Cache Stampede

A cache stampede occurs when many requests simultaneously discover that the same cache entry is missing.

All those requests may query the database at approximately the same time.

Example:

```text
Redis:
reviews:1 -> Missing

Request A -> SQLite
Request B -> SQLite
Request C -> SQLite
Request D -> SQLite
```

This creates unnecessary database workload.

### 12.1 Possible Solutions

Some approaches include:

- Request coalescing: allow one request to fetch the data while others wait.
- Distributed locking: coordinate cache population across processes.
- Early refresh: refresh entries before they expire.
- Randomized TTL: avoid many keys expiring simultaneously.

Our current project does not implement cache stampede prevention.

For this learning project, the simple cache-aside implementation is sufficient.

For a high-traffic production system, stampede prevention could be considered after measuring actual database load.

---

## 13. Current Project Architecture

Our project keeps caching logic in one module:

```text
src/
└── mediareviewsystem/
    ├── database.py
    ├── models.py
    ├── factory.py
    ├── operations.py
    ├── notifications.py
    └── cache.py
```

Responsibilities:

| File | Responsibility |
|---|---|
| `database.py` | Creates SQLite connections and database tables |
| `operations.py` | Handles review operations and integrates caching |
| `cache.py` | Communicates with Redis |
| `models.py` | Defines media and review data classes |
| `factory.py` | Creates media objects |
| `notifications.py` | Handles review notifications |

There is no separate cache service or repository layer.

### 13.1 Redis Connection

Our `cache.py` defines:

```python
def get_redis_connection():
    return redis.Redis(
        host="localhost",
        port=6379,
        db=0,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2
    )
```

Important settings:

| Setting | Purpose |
|---|---|
| `host` | Redis server address |
| `port` | Redis server port |
| `db` | Redis logical database number |
| `decode_responses=True` | Returns strings instead of bytes |
| `socket_connect_timeout=2` | Limits connection establishment time |
| `socket_timeout=2` | Limits socket operation time |

The application connects to Redis on the local machine using port `6379`.

### 13.2 Reading Cached Reviews

Our cache function:

```python
def get_cached_reviews(media_id):
    try:
        connection = get_redis_connection()
        cached_reviews = connection.get(f"reviews:{media_id}")

        if cached_reviews:
            return json.loads(cached_reviews)

    except redis.exceptions.RedisError:
        print("Redis unavailable. Fetching reviews from SQLite.")

    return None
```

The function:

1. Creates a Redis connection.
2. Searches for the key belonging to the media ID.
3. Returns deserialized data if the key exists.
4. Returns `None` if the key does not exist.
5. Handles Redis connection and operation errors.

### 13.3 Storing Cached Reviews

Our cache function:

```python
def cache_reviews(media_id, reviews):
    try:
        connection = get_redis_connection()

        connection.set(
            f"reviews:{media_id}",
            json.dumps(reviews),
            ex=300
        )

    except redis.exceptions.RedisError:
        print("Redis unavailable. Reviews were not cached.")
```

The function serializes the reviews into JSON and stores them for five minutes.

### 13.4 Invalidating Cached Reviews

Our cache function:

```python
def clear_cached_reviews(media_id):
    try:
        connection = get_redis_connection()
        connection.delete(f"reviews:{media_id}")

    except redis.exceptions.RedisError:
        print("Redis unavailable. Cache invalidation skipped.")
```

It removes the cache key for the specified media ID.

### 13.5 Integration with Review Operations

The review retrieval operation in `operations.py` follows this logic:

```python
def get_media_reviews(media_id):
    cached_reviews = get_cached_reviews(media_id)

    if cached_reviews is not None:
        return [tuple(review) for review in cached_reviews]

    connection = get_connection()

    try:
        reviews = connection.execute(
            """
            SELECT users.username, reviews.rating, reviews.review_text
            FROM reviews
            JOIN users ON reviews.user_id = users.user_id
            WHERE reviews.media_id = ?
            """,
            (media_id,)
        ).fetchall()

        cache_reviews(media_id, reviews)

        return reviews

    finally:
        connection.close()
```

The important point is that Redis is checked before SQLite.

A cache hit avoids the database query.

A cache miss triggers the SQLite query and populates Redis.

### 13.6 Review Write Integration

After a successful review insertion:

```python
connection.commit()
clear_cached_reviews(media_id)
```

After a successful review update:

```python
connection.commit()

if cursor.rowcount > 0:
    clear_cached_reviews(media_id)
```

This ensures that the relevant cache entry is invalidated after a successful change.

---

## 14. Redis Setup Using Docker

We run Redis through Docker.

The container was created using:

```powershell
docker run -d --name media-review-redis --restart unless-stopped -p 6379:6379 redis:7-alpine
```

Explanation:

| Option | Meaning |
|---|---|
| `docker run` | Creates and starts a container |
| `-d` | Runs in detached mode |
| `--name` | Assigns a container name |
| `--restart unless-stopped` | Restarts unless manually stopped |
| `-p 6379:6379` | Maps host port 6379 to container port 6379 |
| `redis:7-alpine` | Redis image |

### 14.1 Verify the Container

```powershell
docker ps
```

Expected container name:

```text
media-review-redis
```

### 14.2 Test Redis

```powershell
docker exec -it media-review-redis redis-cli ping
```

Expected output:

```text
PONG
```

### 14.3 Open the Redis CLI

```powershell
docker exec -it media-review-redis redis-cli
```

Useful commands:

```redis
PING
KEYS *
GET reviews:1
EXISTS reviews:1
TTL reviews:1
DEL reviews:1
```

`KEYS *` is useful for local learning and inspection. In production, avoid using it on large databases because it can block Redis while scanning keys.

---

## 15. Functional Verification

We verified Redis integration using actual application operations.

### 15.1 Cache Miss

Initially, the cache key did not exist.

```redis
EXISTS reviews:1
```

Expected:

```text
(integer) 0
```

The application then fetched reviews from SQLite and populated Redis.

### 15.2 Cache Population

After requesting reviews:

```redis
GET reviews:1
```

Redis returned a JSON representation of the review records.

The TTL was also checked:

```redis
TTL reviews:1
```

The returned value was a positive number below 300 seconds because some time had already passed since insertion.

### 15.3 Cache Invalidation After Insert

After submitting a new review for media ID `1`:

```redis
EXISTS reviews:1
```

Expected:

```text
(integer) 0
```

The cache entry was removed.

The next review request fetched the updated reviews from SQLite and repopulated Redis.

### 15.4 Cache Invalidation After Update

After updating an existing review, the corresponding Redis key was removed.

A subsequent read returned the updated rating and review text.

### 15.5 Redis Unavailable

Redis was stopped temporarily.

The application still executed:

```powershell
uv run python .\media_review.py --reviews 1
```

The application displayed warnings indicating that Redis was unavailable.

It then retrieved the reviews from SQLite successfully.

This verified that Redis is not required for the core review retrieval functionality.

---

## 16. Testing Strategy

Caching needs tests for both successful and failure scenarios.

Our project has an automated pytest suite containing 27 tests in total.

The Redis integration was also manually verified using the actual Redis container.

### 16.1 Important Cache Scenarios

| Scenario | Expected behaviour |
|---|---|
| Cache hit | Return cached reviews |
| Cache miss | Fetch from SQLite and populate Redis |
| Review inserted | Invalidate relevant key |
| Review updated | Invalidate relevant key |
| Redis unavailable during read | Fetch from SQLite |
| Redis unavailable during write | Return SQLite result |
| Redis unavailable during invalidation | Continue application operation |
| Cache expires | Next request fetches from SQLite |

### 16.2 Isolating Redis During Automated Tests

Tests should not modify the real development cache.

The test fixture can replace the cache functions with simple no-operation functions:

```python
monkeypatch.setattr(
    operations,
    "get_cached_reviews",
    lambda media_id: None
)

monkeypatch.setattr(
    operations,
    "cache_reviews",
    lambda media_id, reviews: None
)

monkeypatch.setattr(
    operations,
    "clear_cached_reviews",
    lambda media_id: None
)
```

This keeps automated tests focused on SQLite operations and prevents test data from contaminating the development Redis cache.

The fixture also uses a temporary SQLite database.

### 16.3 Run the Test Suite

```powershell
uv run pytest -v
```

The latest recorded full test run completed with:

```text
27 passed
```

This is the overall project test result, not a claim that every Redis failure scenario has a dedicated automated test.

---

## 17. Important Design Decisions

| Decision | Reason |
|---|---|
| SQLite remains the source of truth | Cache loss must not cause permanent data loss |
| Redis stores review lists | Reviews are a suitable repeated-read candidate |
| Cache-aside pattern | Application controls cache reads and writes |
| JSON serialization | Simple and compatible with Python |
| Five-minute TTL | Limits the lifetime of stale entries |
| Invalidate after successful writes | Prevents normal review updates from leaving old cache data |
| Redis errors are handled | Application can continue using SQLite |
| Redis runs in Docker | Easy local setup and isolation |
| Tests isolate Redis | Prevents test data from affecting the development cache |

---

## 18. Limitations and Future Improvements

The current implementation is intentionally simple.

Potential improvements include:

1. Cache media details and top-rated results.
2. Add cache hit/miss metrics.
3. Use structured logging instead of `print()` warnings.
4. Add automated tests specifically for Redis behaviour.
5. Add cache stampede prevention if traffic justifies it.
6. Consider retry or reconciliation strategies for failed invalidation.
7. Move Redis configuration into environment variables.
8. Consider a shared Redis connection strategy if connection overhead becomes significant.

These are future improvements, not features currently implemented.

---

## 19. Whiteboard and Interview Preparation

### Q1. What is caching?

Caching stores frequently accessed data in a faster storage system to reduce repeated database queries and improve response time.

### Q2. What is Redis?

Redis is an in-memory data store that supports key-value storage and several data structures.

### Q3. Why use Redis with SQLite?

SQLite provides permanent relational storage, while Redis provides faster access to selected temporary data.

### Q4. What is cache-aside?

Cache-aside is a pattern where the application checks the cache first, queries the database on a miss, and then stores the result in the cache.

### Q5. What is a cache hit?

A cache hit occurs when the requested information is found in the cache.

### Q6. What is a cache miss?

A cache miss occurs when the requested information is not present in the cache.

### Q7. What is TTL?

TTL stands for Time To Live. It defines how long a cached entry remains available.

Our project uses 300 seconds.

### Q8. What is cache invalidation?

Cache invalidation removes outdated cached information when the original database information changes.

### Q9. Why update SQLite before invalidating Redis?

SQLite is the source of truth. We invalidate the cache only after the database operation succeeds.

### Q10. What happens when Redis is unavailable?

The application handles Redis errors and retrieves review information directly from SQLite.

### Q11. What is a cache stampede?

A cache stampede occurs when many requests simultaneously encounter a cache miss and query the database for the same information.

### Q12. What is stale data?

Stale data is outdated cached information that no longer matches the original database state.

### Q13. Why use JSON instead of pickle?

JSON is readable, portable, and suitable for basic data types. It also avoids the risks associated with deserializing untrusted pickle data.

### Q14. Is Redis the permanent storage system in this project?

No. SQLite is the permanent source of truth. Redis stores temporary copies of selected review data.

### Q15. Does our application stop working if Redis is unavailable?

No. The application falls back to SQLite for review retrieval.

### Q16. What is the purpose of cache invalidation after a review update?

It prevents the application from returning an outdated review list from Redis after the database has changed.

### Q17. Does our implementation prevent cache stampedes?

No. It uses a basic cache-aside strategy. Stampede prevention is a possible future improvement.

---

## 20. Whiteboard Exercise

Draw the following flow:

```text
             User requests reviews
                      |
                      v
              operations.py
                      |
                      v
                Check Redis
                      |
             +--------+--------+
             |                 |
             v                 v
         Cache Hit          Cache Miss
             |                 |
             v                 v
       Return reviews      Query SQLite
                               |
                               v
                         Fetch reviews
                               |
                               v
                         Store in Redis
                               |
                               v
                         Return reviews
```

Now explain the write flow:

```text
             User submits review
                      |
                      v
                 SQLite INSERT
                      |
                      v
                   COMMIT
                      |
                      v
              Delete Redis key
                      |
                      v
              Cache invalidated
```

Be prepared to explain what happens if Redis fails at each stage.

---

## 21. Final Summary

The Media Review System uses Redis to cache review lists and reduce repeated SQLite queries.

The implementation follows the cache-aside pattern:

- Redis is checked before SQLite.
- Cache misses trigger database queries.
- Retrieved reviews are stored as JSON.
- Cached entries expire after five minutes.
- Successful review insertions and updates invalidate the corresponding cache key.
- Redis errors are handled so that SQLite remains usable.

The most important architectural principle is:

**Redis improves performance, but SQLite remains the source of truth.**