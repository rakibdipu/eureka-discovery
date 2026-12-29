"""EurekaDiscovery: Lightweight service discovery and health-check registry."""

from .registry import ServiceInstance, ServiceRegistry
from .server import create_server

__all__ = ["ServiceInstance", "ServiceRegistry", "create_server"]
__version__ = "0.1.0"
