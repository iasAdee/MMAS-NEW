"""MMAS — Mess Management and Audit System (Full-stack Python 3.11 Entry Point)."""

from __future__ import annotations

import os
from http.server import ThreadingHTTPServer

from mmas.db import init_db
from mmas.server import MMASHandler


def main() -> None:
    init_db()
    port = int(os.environ.get("PORT", "3000"))
    host = "0.0.0.0"
    server = ThreadingHTTPServer((host, port), MMASHandler)
    print(f"MMAS Python server listening on http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
