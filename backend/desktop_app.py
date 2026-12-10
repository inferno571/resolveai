"""Open the local ResolveAI workspace in a dedicated Windows application window."""
import ctypes
import os
from pathlib import Path
import secrets
import subprocess
import sys
from threading import Thread

from launch_lab import open_server

def run():
    from resolveai.credentials import read
    os.environ.update(read())
    from main import app
    from resolveai.desktop_api import enable
    profile = Path(os.environ["LOCALAPPDATA"]) / "ResolveAI" / "Window"
    edge = next((p for root in ("ProgramFiles(x86)", "ProgramFiles","LOCALAPPDATA")
                 if (p := Path(os.environ.get(root,"."))/"Microsoft/Edge/Application/msedge.exe").is_file()), None)
    if not edge:
        raise RuntimeError("Install Microsoft Edge to open the ResolveAI desktop window.")
    with open_server(app,18765) as server:
        url = f"http://127.0.0.1:{server.server_port}"
        token = secrets.token_urlsafe(32)
        enable(app,url,token)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            subprocess.run([str(edge), "--app="+url+"/#desktop="+token, "--user-data-dir="+str(profile),
                            "--no-first-run","--disable-background-mode"],check=True)
        finally:
            server.shutdown()
            thread.join()

if __name__ == "__main__":
    # pythonw has no stderr; wsgiref expects a writable error stream.
    if sys.stderr is None:
        sys.stderr = open(os.devnull,"w")
    if sys.stdout is None:
        sys.stdout = open(os.devnull,"w")
    try:
        run()
    except Exception as exc:
        ctypes.windll.user32.MessageBoxW(None, str(exc), "ResolveAI could not start", 16)
        sys.exit(1)
