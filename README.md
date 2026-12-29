<p align="center">
  <img src="assets/banner.jpg" alt="EurekaDiscovery Banner" width="100%">
</p>

<h1 align="center">EurekaDiscovery</h1>

<p align="center">
  <strong>Lightweight, zero-dependency service discovery registry with TTL heartbeats &amp; round-robin HTTP API.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/Dependencies-Zero-0EA5E9" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/Tests-2%2F2%20passing-10B981" alt="Tests Passing">
  <img src="https://img.shields.io/badge/License-MIT-F59E0B" alt="MIT License">
</p>

---

## Overview

**EurekaDiscovery** is a minimal, thread-safe microservice registry built with pure Python. Services register themselves with tags, metadata, and a TTL, send periodic heartbeats to stay healthy, and clients discover or resolve instances via round-robin load balancing — either directly in Python or over a built-in HTTP JSON server.

## Architecture

```mermaid
flowchart LR
    S1["Service A\nPOST /register"] --> REG["ServiceRegistry\n(RLock + TTL expiry)"]
    S2["Service B\nPOST /heartbeat"] --> REG
    REG --> C["Client\nGET /services/<name>"]
```

## Features

- **Thread-Safe Registry**: protected with `threading.RLock()` for concurrent HTTP requests.
- **TTL Health Management**: automatic expiration (`prune_expired()`) when instances stop sending heartbeats.
- **Tag Filtering**: isolate environments or capabilities (`discover("inference", tag="gpu")`).
- **Round-Robin Load Balancing**: `resolve(service_name, tag=...)` evenly distributes traffic across healthy instances.
- **Built-in HTTP JSON Server**: powered by stdlib `ThreadingHTTPServer`.

## Project Structure

```text
eureka-discovery/
├── assets/
│   └── banner.jpg                # Hero banner
├── src/
│   └── eureka_discovery/
│       ├── __init__.py           # Public API exports
│       ├── registry.py           # ServiceInstance & ServiceRegistry
│       ├── server.py             # Stdlib ThreadingHTTPServer JSON API
│       └── cli.py                # Server launcher CLI
├── tests/
│   └── test_eureka_discovery.py  # 2 unit tests
├── pyproject.toml
└── README.md
```

## Installation

```bash
git clone https://github.com/rakibdipu/eureka-discovery.git
cd eureka-discovery
pip install -e .
```

## Quick Start

### Python API

```python
from eureka_discovery import ServiceRegistry

reg = ServiceRegistry()
reg.register("inference", "127.0.0.1", 8001, tags=["gpu"])
reg.register("inference", "127.0.0.1", 8002, tags=["gpu"])

next_node = reg.resolve("inference", tag="gpu")
print("Selected:", next_node.address)
```

### HTTP Server

```bash
eureka-discovery --host 127.0.0.1 --port 8761
```

*(Without installing, run with `PYTHONPATH=src python3 -m eureka_discovery.cli --port 8761`)*

## HTTP Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Returns `{"status": "ok"}`. |
| `GET` | `/services` | Lists all healthy services grouped by name. |
| `GET` | `/services/<name>?tag=<t>` | Discovers healthy instances for `<name>` (optional tag filter). |
| `POST` | `/register` | Registers or updates an instance (`service_name`, `host`, `port`, optional `tags`, `ttl_seconds`). |
| `POST` | `/heartbeat` | Refreshes TTL for (`service_name`, `instance_id`). |
| `POST` | `/deregister` | Removes (`service_name`, `instance_id`). |

## Running Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## License

MIT License
