"""Windows current-user DPAPI credential store for the desktop application."""
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import tempfile
from threading import Lock

lock = Lock()
class Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]

def protect(data, decrypt=False):
    source = ctypes.create_string_buffer(data)
    src = Blob(len(data), ctypes.cast(source, ctypes.c_void_p))
    dst = Blob()
    api = ctypes.windll.crypt32
    fn = api.CryptUnprotectData if decrypt else api.CryptProtectData
    if not fn(ctypes.byref(src), None, None, None, None, 1, ctypes.byref(dst)):
        raise ctypes.WinError()
    try:
        return ctypes.string_at(dst.data, dst.size)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(dst.data))

def location():
    return Path(os.environ["LOCALAPPDATA"]) / "ResolveAI" / "credentials.dat"

def read():
    p = location()
    return json.loads(protect(p.read_bytes(), True)) if p.exists() else {}

def update(values):
    with lock:
        merged = {**read(), **values}
        path = location()
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
            tmp.write(protect(json.dumps(merged).encode()))
        os.replace(tmp.name, path)
        os.environ.update(values)
