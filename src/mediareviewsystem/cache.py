import json
import redis


# Connect to Redis
def get_redis_connection():
    return redis.Redis(
        host="localhost",
        port=6379,
        db=0,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2
    )


# Retrieve cached reviews
def get_cached_reviews(media_id):
    try:
        connection = get_redis_connection()
        cached_reviews = connection.get(f"reviews:{media_id}")

        if cached_reviews:
            print("(Reviews loaded from Redis cache)")
            return json.loads(cached_reviews)

    except redis.exceptions.RedisError:
        print("Redis unavailable. Fetching reviews from SQLite.")

    return None


# Store reviews in Redis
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


# Clear cached reviews
def clear_cached_reviews(media_id):
    try:
        connection = get_redis_connection()
        connection.delete(f"reviews:{media_id}")

    except redis.exceptions.RedisError:
        print("Redis unavailable. Cache invalidation skipped.")