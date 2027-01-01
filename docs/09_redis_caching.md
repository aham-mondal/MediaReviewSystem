# Redis Caching

## 1. What and why

A **cache** is a fast, temporary copy of data. **Redis** is a program that
keeps data in memory, so reading it is very fast. We cache the **review list of
a media item**. SQLite remains the real storage.

## 2. Setup

```powershell
docker run -d --name media-review-redis --restart unless-stopped -p 6379:6379 redis:7-alpine
docker start media-review-redis      # if it already exists
```

## 3. Cache-aside pattern (draw this)

```text
           --reviews 1
                │
        Is "reviews:1" in Redis?
          │                 │
         yes                no
          │                 ▼
          │            query SQLite
          │                 ▼
          │        save in Redis for 300 s
          ▼                 ▼
             print the reviews
```

- **Cache hit:** found in Redis. **Cache miss:** not found.
- **Key:** `reviews:<media_id>`.
- **TTL** (time to live): 300 seconds, then Redis deletes the key itself.

## 4. Invalidation

When a review is added or updated, the saved list is wrong, so we **delete**
the key. The next read fetches fresh data. We delete **after** `commit()`, so a
new copy is never built from data that was not saved.

## 5. JSON

Redis stores text. `json.dumps` turns the list into text and `json.loads` turns
it back. JSON has no tuples, so they come back as lists, and
`get_media_reviews` converts them to tuples again.

## 6. When Redis is off

Every Redis call is inside `try`/`except RedisError`. The app prints a warning
and uses SQLite. The 2-second timeouts stop it waiting too long.

## 7. Look inside Redis

```powershell
docker exec media-review-redis redis-cli GET reviews:1
docker exec media-review-redis redis-cli TTL reviews:1
```

`TTL` answers with the seconds left, or `-2` if the key does not exist.

## 8. Questions you may be asked

**"Frequently accessed" reviews: how is that handled?** A list is cached when
it is read, and expires after 5 minutes. Popular media are read again and again,
so they are usually served from Redis. We do not count how often each is read.

**Can the cache be out of date?** Rarely: if Redis is down during the delete, or
a read and a write overlap at the same moment. The 5-minute TTL limits it.

**Is data lost if Redis restarts?** No. SQLite has everything.

**Limitations?** Host and port are fixed as `localhost:6379`, and every use of
this app on the same Redis shares the same keys.
