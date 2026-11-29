"""Redis data provider.

Layout (``prefix`` defaults to ``qa``):
    qa:<entity>:<key>      -> HASH with the record's fields
    qa:<entity>:__keys__   -> SET of all record keys of the entity
"""

from __future__ import annotations

import redis

from framework.data.base import DataNotFoundError, DataProvider, DataSourceError, Record, normalise
from framework.data.registry import register_provider

INDEX_SUFFIX = "__keys__"


@register_provider("redis")
class RedisDataProvider(DataProvider):
    def __init__(self, url: str, prefix: str = "qa", client: redis.Redis | None = None) -> None:
        self.url = url
        self.prefix = prefix
        self._client = client

    @classmethod
    def from_settings(cls, settings) -> RedisDataProvider:
        return cls(settings.redis_url, settings.redis_prefix)

    @property
    def client(self) -> redis.Redis:
        if self._client is None:
            self._client = redis.Redis.from_url(
                self.url, decode_responses=True, socket_connect_timeout=2, socket_timeout=5
            )
        return self._client

    def record_key(self, entity: str, key: str) -> str:
        return f"{self.prefix}:{entity}:{key}"

    def index_key(self, entity: str) -> str:
        return f"{self.prefix}:{entity}:{INDEX_SUFFIX}"

    def is_available(self) -> bool:
        try:
            return bool(self.client.ping())
        except redis.RedisError:
            return False

    def get(self, entity: str, key: str) -> Record:
        try:
            data = self.client.hgetall(self.record_key(entity, key))
        except redis.RedisError as exc:
            raise DataSourceError(f"[redis] {exc}") from exc
        if not data:
            raise DataNotFoundError(f"[redis] No record with key '{key}' in '{entity}'")
        return normalise({"key": key, **data})

    def get_all(self, entity: str) -> list[Record]:
        try:
            keys = sorted(self.client.smembers(self.index_key(entity)))
            if not keys:
                raise DataNotFoundError(f"[redis] Entity '{entity}' has no records")
            pipe = self.client.pipeline()
            for key in keys:
                pipe.hgetall(self.record_key(entity, key))
            hashes = pipe.execute()
        except redis.RedisError as exc:
            raise DataSourceError(f"[redis] {exc}") from exc
        return [normalise({"key": k, **h}) for k, h in zip(keys, hashes, strict=True) if h]

    def put(self, entity: str, record: dict[str, str]) -> None:
        """Write (or overwrite) one record - used by the seeder and by tests that need fresh data."""
        key = record["key"]
        fields = {k: "" if v is None else str(v) for k, v in record.items() if k != "key"}
        pipe = self.client.pipeline()
        pipe.delete(self.record_key(entity, key))
        if fields:
            pipe.hset(self.record_key(entity, key), mapping=fields)
        pipe.sadd(self.index_key(entity), key)
        pipe.execute()

    def clear_entity(self, entity: str) -> None:
        keys = self.client.smembers(self.index_key(entity))
        if keys:
            self.client.delete(*(self.record_key(entity, k) for k in keys))
        self.client.delete(self.index_key(entity))

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
