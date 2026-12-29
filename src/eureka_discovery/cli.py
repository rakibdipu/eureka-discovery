"""Command-line interface for EurekaDiscovery."""

from __future__ import annotations

import argparse
from typing import Optional

from .server import create_server


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="eureka-discovery")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8761)
    args = parser.parse_args(argv)

    server = create_server(host=args.host, port=args.port)
    print(f"EurekaDiscovery listening on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
