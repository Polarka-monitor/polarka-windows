"""IronMiner (truenorth-ironminer, GPL v2, by Ironfist) run as a separate program, mining for the Polarka pool.

The miner is not part of this program: it is started as cpuminer.exe from the folder next to it, with its own
licence and source (see THIRD_PARTY.md), and stopped again. What it does is read from its own API on 127.0.0.1
("summary": hash rate, accepted and rejected shares) and from its log lines.
"""

import collections
import os
import socket
import subprocess
import sys
import threading
import time

POOL_STRATUM = "stratum+tcp://pool.polarka.org:3333"
API_PORT = 4048
LOG_LINES = 300


def miner_path():
    """cpuminer.exe next to the program (PyInstaller unpacks it there), or POLARKA_MINER for development."""
    given = os.environ.get("POLARKA_MINER")
    if given:
        return given
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    name = "cpuminer.exe" if sys.platform == "win32" else "cpuminer"
    return os.path.join(base, "ironminer", name)


def threads_available():
    return os.cpu_count() or 1


def command(address, threads, pool=POOL_STRATUM, api_port=API_PORT, path=None):
    if not isinstance(threads, int) or not 1 <= threads <= 1024:
        raise ValueError("threads is a whole number from 1")
    if not address or any(c.isspace() for c in address):
        raise ValueError("an address without spaces")
    return [path or miner_path(), "-a", "randomx", "-o", pool, "-u", address, "-p", "x", "-t", str(threads),
            "--no-color", "-b", "127.0.0.1:%d" % api_port]


def parse_summary(text):
    """'NAME=cpuminer-opt;...;HS=1367.08;ACC=4;REJ=0;...|' -> {"hashrate": 1367.08, "accepted": 4, "rejected": 0}"""
    fields = {}
    for part in text.strip().strip("|").split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            fields[k.strip()] = v.strip()
    out = {}
    try:
        out["hashrate"] = float(fields["HS"])
    except (KeyError, ValueError):
        pass
    for key, name in (("ACC", "accepted"), ("REJ", "rejected"), ("UPTIME", "uptime")):
        try:
            out[name] = int(fields[key])
        except (KeyError, ValueError):
            pass
    return out


def notice_of(line):
    """A log line the user should see as a hint, or None."""
    low = line.lower()
    if "large page" in low or "huge page" in low or "lock pages" in low:
        return "LARGE_PAGES"
    if "stratum connection failed" in low or "connection refused" in low or "failed to connect" in low:
        return "NO_POOL"
    return None


class Miner:
    def __init__(self, path=None, api_port=API_PORT):
        self.path, self.api_port = path, api_port
        self.proc = None
        self.lines = collections.deque(maxlen=LOG_LINES)
        self.notices = set()
        self._lock = threading.Lock()
        self.started = None

    def running(self):
        return self.proc is not None and self.proc.poll() is None

    def start(self, address, threads):
        if self.running():
            return
        args = command(address, threads, api_port=self.api_port, path=self.path)
        if not os.path.isfile(args[0]):
            raise FileNotFoundError(args[0])
        flags = 0
        if sys.platform == "win32":
            flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS
        self.lines.clear()
        self.notices.clear()
        self.proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                     creationflags=flags, cwd=os.path.dirname(args[0]) or None)
        self.started = time.time()
        threading.Thread(target=self._read, args=(self.proc,), daemon=True).start()

    def _read(self, proc):
        try:
            self._lines_of(proc)
        except (ValueError, OSError):        # the pipe was closed by stop()
            pass

    def _lines_of(self, proc):
        for raw in iter(proc.stdout.readline, b""):
            line = raw.decode("utf-8", "replace").rstrip()
            if not line:
                continue
            with self._lock:
                self.lines.append(line)
                n = notice_of(line)
                if n:
                    self.notices.add(n)

    def stop(self, wait=5.0):
        proc, self.proc = self.proc, None
        if proc is None or proc.poll() is not None:
            return
        proc.terminate()
        try:
            proc.wait(wait)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(wait)
        if proc.stdout is not None:
            proc.stdout.close()

    def summary(self, timeout=2.0):
        """What the miner's API says now, or {} when it does not answer."""
        if not self.running():
            return {}
        try:
            with socket.create_connection(("127.0.0.1", self.api_port), timeout=timeout) as s:
                s.sendall(b"summary")
                s.settimeout(timeout)
                data = b""
                while not data.endswith(b"|") and len(data) < 4096:
                    chunk = s.recv(1024)
                    if not chunk:
                        break
                    data += chunk
            return parse_summary(data.decode("ascii", "replace"))
        except OSError:
            return {}

    def recent(self, n=60):
        with self._lock:
            return list(self.lines)[-n:]
