"""Launch the coding lab assistant in the default browser."""
import errno
import os
import socket
import sys
import threading
import webbrowser
from pathlib import Path
from wsgiref.simple_server import make_server, WSGIRequestHandler
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer


class LocalServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"

    def server_bind(self):
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def open_server(app, preferred):
    # Fixed alternatives let returning users keep the same browser storage origin.
    ports = (preferred, 18765, 28765, 0) if preferred else (0,)
    for port in dict.fromkeys(ports):
        try:
            return make_server("127.0.0.1", port, app, LocalServer, WSGIRequestHandler)
        except OSError as exc:
            if exc.errno not in {errno.EACCES, errno.EADDRINUSE} and getattr(exc, "winerror", None) not in {10013, 10048}:
                raise
            if port == 0:
                raise SystemExit(f"Windows or the host denied every available loopback port ({exc}).") from exc
            print(f"Local port {port} is unavailable. Trying another port.", flush=True)


def main():
    os.chdir(Path(__file__).resolve().parent)
    from main import app

    try:
        port = int(os.environ.get("LAB_PORT", "8765"))
        if not 0 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise SystemExit("LAB_PORT must be a number between 0 and 65535.") from None
    with open_server(app, port) as server:
        url = f"http://127.0.0.1:{server.server_port}"
        print(f"ResolveAI is ready at {url}. Keep this window open.", flush=True)
        if "--no-browser" not in sys.argv:
            threading.Timer(0.5, lambda: webbrowser.open(url)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
