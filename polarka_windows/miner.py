"""IronMiner (truenorth-ironminer, GPL v2, by Ironfist) run as a separate program, mining for the Polarka pool.

The miner is not part of this program: it is started as cpuminer.exe from the folder next to it, with its own
licence and source (see THIRD_PARTY.md), and stopped again. What it does is read from its own API on 127.0.0.1
("summary": hash rate, accepted and rejected shares) and from its log lines.

On Windows the miner runs in a job object that ends it when this program ends, however it ends (closed, killed
in Task Manager, crashed): a miner must never be left running without a window (review, 6 December 2026).
"""

import collections
import ctypes
import os
import socket
import subprocess
import sys
import threading
import time

POOL_STRATUM = "stratum+tcp://pool.polarka.org:3333"
API_PORT = 4048
LOG_LINES = 300


def frozen():
    return bool(getattr(sys, "frozen", False))


def miner_path():
    """cpuminer.exe in the ironminer folder beside the program; POLARKA_MINER only in development."""
    given = os.environ.get("POLARKA_MINER")
    if given and not frozen():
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
    if "address already in use" in low or ("api" in low and "bind" in low and "fail" in low):
        return "PORT_BUSY"
    return None


# ---------------------------------------------------------------------------------------------------- job object

class _Job:
    """A Windows job object with JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE: its processes end when its last handle
    closes, which Windows does when this program ends."""

    def __init__(self):
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateJobObjectW.restype = wintypes.HANDLE
        k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        k.SetInformationJobObject.restype = wintypes.BOOL
        k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        k.AssignProcessToJobObject.restype = wintypes.BOOL

        class IO(ctypes.Structure):
            _fields_ = [(n, ctypes.c_ulonglong) for n in ("r", "w", "o", "rb", "wb", "ob")]

        class Basic(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
                        ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                        ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                        ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]

        class Extended(ctypes.Structure):
            _fields_ = [("Basic", Basic), ("Io", IO), ("ProcessMemoryLimit", ctypes.c_size_t),
                        ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                        ("PeakJobMemoryUsed", ctypes.c_size_t)]

        self.k = k
        self.handle = k.CreateJobObjectW(None, None)
        if not self.handle:
            raise OSError("CreateJobObject failed (%d)" % ctypes.get_last_error())
        info = Extended()
        info.Basic.LimitFlags = 0x2000          # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not k.SetInformationJobObject(self.handle, 9, ctypes.byref(info), ctypes.sizeof(info)):   # Extended info
            raise OSError("SetInformationJobObject failed (%d)" % ctypes.get_last_error())

    def add(self, proc):
        if not self.k.AssignProcessToJobObject(self.handle, int(proc._handle)):
            raise OSError("AssignProcessToJobObject failed (%d)" % ctypes.get_last_error())


class Miner:
    def __init__(self, path=None, api_port=API_PORT):
        self.path, self.api_port = path, api_port
        self.proc = None
        self.lines = collections.deque(maxlen=LOG_LINES)
        self.notices = set()
        self._lock = threading.Lock()
        self._job = None
        self.started = None
        self.stopped_by_us = True

    def running(self):
        p = self.proc           # read once: stop() may set it to None from another thread
        return p is not None and p.poll() is None

    def ended_by_itself(self):
        """The exit code when the miner ended without being stopped, else None."""
        p = self.proc
        if p is not None and not self.stopped_by_us:
            return p.poll()
        return None

    def start(self, address, threads):
        if self.running():
            return
        args = command(address, threads, api_port=self.api_port, path=self.path)
        if not os.path.isfile(args[0]):
            raise FileNotFoundError(args[0])
        flags = 0
        if sys.platform == "win32":
            flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS
            if self._job is None:
                self._job = _Job()
        self.lines.clear()
        self.notices.clear()
        proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                creationflags=flags, cwd=os.path.dirname(args[0]) or None)
        if sys.platform == "win32":
            try:
                self._job.add(proc)             # cpuminer starts no processes of its own, so this is in time
            except OSError:
                proc.kill()
                proc.wait(5)
                raise
        self.proc, self.stopped_by_us, self.started = proc, False, time.time()
        threading.Thread(target=self._read, args=(proc,), daemon=True).start()

    def _read(self, proc):
        try:
            for raw in iter(proc.stdout.readline, b""):
                line = raw.decode("utf-8", "replace").rstrip()
                if not line:
                    continue
                with self._lock:
                    self.lines.append(line)
                    n = notice_of(line)
                    if n:
                        self.notices.add(n)
        except (ValueError, OSError):           # the pipe was closed by stop()
            pass

    def stop(self, wait=5.0):
        proc = self.proc
        self.stopped_by_us = True
        if proc is None:
            return
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(wait)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(wait)
        if proc.stdout is not None:
            proc.stdout.close()
        self.proc = None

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

