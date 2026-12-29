"""Thread-safe in-memory service discovery registry with TTL heartbeats."""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Optional


@dataclass
class ServiceInstance:
    """Registered microservice instance."""

    service_name: str
    host: str
    port: int
    instance_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    ttl_seconds: float = 30.0
    last_heartbeat: float = field(default_factory=time.time)

    @property
    def address(self) -> str:
        return f"{self.host}:{self.port}"

    def is_expired(self, now: Optional[float] = None) -> bool:
        current = time.time() if now is None else now
        return (current - self.last_heartbeat) > self.ttl_seconds

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["address"] = self.address
        return payload


class ServiceRegistry:
    """Service registry supporting registration, heartbeats, tags, and round-robin lookup."""

    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self._lock = threading.RLock()
        self._clock = clock
        self._services: dict[str, dict[str, ServiceInstance]] = {}
        self._rr_counters: dict[str, int] = {}

    def register(
        self,
        service_name: str,
        host: str,
        port: int,
        instance_id: Optional[str] = None,
        tags: Optional[list[str]] = None,
        metadata: Optional[dict[str, Any]] = None,
        ttl_seconds: float = 30.0,
    ) -> ServiceInstance:
        """Register (or update) a service instance."""
        with self._lock:
            now = self._clock()
            instance = ServiceInstance(
                service_name=service_name,
                host=host,
                port=port,
                instance_id=instance_id or uuid.uuid4().hex[:12],
                tags=list(tags or []),
                metadata=dict(metadata or {}),
                ttl_seconds=ttl_seconds,
                last_heartbeat=now,
            )
            bucket = self._services.setdefault(service_name, {})
            bucket[instance.instance_id] = instance
            return instance

    def heartbeat(self, service_name: str, instance_id: str) -> bool:
        """Refresh the heartbeat timestamp for an instance."""
        with self._lock:
            bucket = self._services.get(service_name)
            if not bucket or instance_id not in bucket:
                return False
            bucket[instance_id].last_heartbeat = self._clock()
            return True

    def deregister(self, service_name: str, instance_id: str) -> bool:
        """Remove a specific instance from the registry."""
        with self._lock:
            bucket = self._services.get(service_name)
            if not bucket or instance_id not in bucket:
                return False
            del bucket[instance_id]
            if not bucket:
                del self._services[service_name]
                self._rr_counters.pop(service_name, None)
            return True

    def prune_expired(self) -> int:
        """Evict all expired instances and return the number removed."""
        with self._lock:
            now = self._clock()
            removed = 0
            empty_services: list[str] = []
            for svc_name, bucket in self._services.items():
                expired_ids = [
                    inst_id for inst_id, inst in bucket.items() if inst.is_expired(now)
                ]
                for inst_id in expired_ids:
                    del bucket[inst_id]
                    removed += 1
                if not bucket:
                    empty_services.append(svc_name)
            for svc_name in empty_services:
                del self._services[svc_name]
                self._rr_counters.pop(svc_name, None)
            return removed

    def discover(
        self,
        service_name: str,
        tag: Optional[str] = None,
    ) -> list[ServiceInstance]:
        """Return all healthy instances for `service_name` (optionally filtered by tag)."""
        with self._lock:
            self.prune_expired()
            bucket = self._services.get(service_name, {})
            instances = list(bucket.values())
            if tag is not None:
                instances = [inst for inst in instances if tag in inst.tags]
            instances.sort(key=lambda inst: inst.instance_id)
            return instances

    def resolve(
        self,
        service_name: str,
        tag: Optional[str] = None,
    ) -> Optional[ServiceInstance]:
        """Select a single healthy instance using round-robin load balancing."""
        with self._lock:
            healthy = self.discover(service_name, tag=tag)
            if not healthy:
                return None
            idx = self._rr_counters.get(service_name, 0) % len(healthy)
            self._rr_counters[service_name] = idx + 1
            return healthy[idx]

    def list_services(self) -> dict[str, list[dict[str, Any]]]:
        """Return all healthy services grouped by service name."""
        with self._lock:
            self.prune_expired()
            return {
                name: [inst.to_dict() for inst in bucket.values()]
                for name, bucket in sorted(self._services.items())
            }
