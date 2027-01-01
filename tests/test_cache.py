import pytest
import redis

from mediareviewsystem import cache


class FakeRedis:
    """A tiny stand-in for Redis that stores values in a dictionary."""

    def __init__(self):
        self.data = {}
        self.expiry = {}

    def get(self, key):
        return self.data.get(key)

    def set(self, key, value, ex=None):
        self.data[key] = value
        self.expiry[key] = ex

    def delete(self, key):
        self.data.pop(key, None)


class BrokenRedis:
    """Behaves like a Redis server that is switched off."""

    def get(self, *args, **kwargs):
        raise redis.exceptions.ConnectionError()

    set = delete = get


@pytest.fixture
def fake_redis(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(cache, "get_redis_connection", lambda: fake)
    return fake


def test_cache_miss_returns_none(fake_redis):
    assert cache.get_cached_reviews(1) is None


def test_stored_reviews_can_be_read_back(fake_redis):
    cache.cache_reviews(1, [("Alice", 5, "Great")])

    assert cache.get_cached_reviews(1) == [["Alice", 5, "Great"]]
    assert fake_redis.expiry["reviews:1"] == 300


def test_clearing_removes_the_entry(fake_redis):
    cache.cache_reviews(1, [("Alice", 5, "Great")])
    cache.clear_cached_reviews(1)

    assert cache.get_cached_reviews(1) is None


def test_app_keeps_working_when_redis_is_down(monkeypatch):
    monkeypatch.setattr(cache, "get_redis_connection", lambda: BrokenRedis())

    assert cache.get_cached_reviews(1) is None
    cache.cache_reviews(1, [])
    cache.clear_cached_reviews(1)
