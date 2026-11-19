"""Start the single-lab workspace for a local demonstration."""
import os
import socket
import sys
import threading
import webbrowser
from pathlib import Path

def main():
    os.chdir(Path(__file__).resolve().parent)
    import uvicorn
    from db.database import init_db
    from db.lab import init_lab, ta_key
    from main import app
    init_db()
    init_lab()
    port = int(os.environ.get("LAB_PORT", "8765"))
    url = f"http://127.0.0.1:{port}"
    if "--show-key" in sys.argv:
        print(ta_key())
        return
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as listener:
        if os.name == "nt":
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            listener.bind(("127.0.0.1",port))
        except OSError as exc:
            raise SystemExit(f"Port {port} is already in use. Open {url} if ResolveAI is already running, or choose a different LAB_PORT.") from exc
        print(f"ResolveAI is opening at {url}\nTA desk key: {ta_key()}\nKeep this window open while using the lab.", flush=True)
        if "--no-browser" not in sys.argv:
            threading.Timer(1,lambda:webbrowser.open(url)).start()
        uvicorn.Server(uvicorn.Config(app,log_level="warning")).run(sockets=[listener])

if __name__ == "__main__":
    main()
