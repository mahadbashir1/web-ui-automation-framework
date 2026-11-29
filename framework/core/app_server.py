"""Starts the bundled demo application in a background thread for the test session."""

from __future__ import annotations

import logging
import threading
import time
import urllib.request
from typing import Any

from werkzeug.serving import BaseWSGIServer, make_server

from framework.utils.logger import get_logger

log = get_logger("AppServer")
logging.getLogger("werkzeug").setLevel(logging.WARNING)  # keep per-request access logs out of reports


class LocalAppServer:
    """Runs a WSGI app on ``host:port`` (port 0 = any free port) until :meth:`stop`."""

    def __init__(self, app: Any, host: str = "127.0.0.1", port: int = 0) -> None:
        self._app = app
        self._host = host
        self._port = port
        self._server: BaseWSGIServer | None = None
        self._thread: threading.Thread | None = None

    @property
    def url(self) -> str:
        if not self._server:
            raise RuntimeError("Server is not running")
        return f"http://{self._host}:{self._server.server_port}"

    def start(self, timeout: float = 10.0) -> LocalAppServer:
        self._server = make_server(self._host, self._port, self._app, threaded=True)
        self._thread = threading.Thread(target=self._server.serve_forever, name="demo-app", daemon=True)
        self._thread.start()
        self._wait_until_healthy(timeout)
        log.info("Demo application started at %s", self.url)
        return self

    def _wait_until_healthy(self, timeout: float) -> None:
        deadline = time.monotonic() + timeout
        last_error: Exception | None = None
        while time.monotonic() < deadline:
            try:
                with urllib.request.urlopen(f"{self.url}/health", timeout=2) as response:
                    if response.status == 200:
                        return
            except OSError as exc:
                last_error = exc
            time.sleep(0.1)
        raise RuntimeError(f"Demo application did not become healthy: {last_error}")

    def stop(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server.server_close()
            log.info("Demo application stopped")
        self._server = None
