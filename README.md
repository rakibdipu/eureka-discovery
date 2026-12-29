<p align="center">
  <img src="assets/banner.jpg" alt="EurekaDiscovery Banner" width="100%">
</p>

# EurekaDiscovery

Lightweight, zero-dependency Python service discovery registry with TTL heartbeats, tag filtering, round-robin resolution, and a built-in HTTP JSON server.

> Upgraded from the original `raisavar/curly-octo-eureka` scaffold into a real, tested Python package.

## Features

- Thread-safe `ServiceRegistry` (`RLock`) with `register`, `heartbeat`, `deregister`, and `prune_expired`
- Tag-based discovery (`discover("api", tag="v1")`)
- Round-robin load balancing (`resolve("api")`)
- Built-in stdlib HTTP JSON server (`GET /health`, `GET /services`, `GET /services/<name>`, `POST /register`, `POST /heartbeat`, `POST /deregister`)

## Quick Usage

```python
from eureka_discovery import ServiceRegistry

reg = ServiceRegistry()
reg.register("inference", "127.0.0.1", 8001, tags=["gpu"])
reg.register("inference", "127.0.0.1", 8002, tags=["gpu"])

instance = reg.resolve("inference", tag="gpu")
print(instance.address)
```

Start the HTTP registry server:

```bash
PYTHONPATH=src python3 -m eureka_discovery.cli --host 127.0.0.1 --port 8761
```

## Running Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
