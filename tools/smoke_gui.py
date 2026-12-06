"""Drives the window through its screens and saves a screenshot of each (macOS development only).

POLARKA_WINDOWS_DEV=1 POLARKA_WINDOWS_HOME=/tmp/pw-smoke POLARKA_MINER=.../cpuminer python3 tools/smoke_gui.py OUTDIR
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "vendor"))
sys.path.insert(0, HERE)

import tkinter as tk  # noqa: E402
from tkinter import ttk  # noqa: E402

from polarka_agent import keys  # noqa: E402
from polarka_windows import app  # noqa: E402

from tkinter import messagebox  # noqa: E402
for _name in ("showerror", "showinfo", "showwarning"):
    setattr(messagebox, _name, (lambda n: lambda title, text, **kw: print("  !!", n, title, "|", text.replace("\n", " | "), flush=True))(_name))
messagebox.askokcancel = lambda *a, **kw: True
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
root = tk.Tk()
ttk.Style().theme_use("clam")
a = app.App(root)
steps = []


def texts_of(w, acc):
    for c in w.winfo_children():
        try:
            t = c.cget("text")
            if t:
                acc.append(str(t)[:90])
        except tk.TclError:
            pass
        try:
            v = c.cget("textvariable")
            if v:
                acc.append("[%s]" % str(root.getvar(str(v)))[:90])
        except tk.TclError:
            pass
        texts_of(c, acc)
    return acc


def shot(name):
    root.update()
    print("==", name, flush=True)
    for t in texts_of(a.body, [])[:40]:
        print("   ", t.replace("\n", " | "))
    if hasattr(a, "hist"):
        print("    history rows:", len(a.hist.get_children()))
    if hasattr(a, "log"):
        print("    miner log:", " / ".join(a.miner.recent(4)))


def later(ms, fn):
    steps.append((ms, fn))


words = keys.new_words(24)
later(800, lambda: shot("1-welcome"))
later(300, lambda: a.show_password("new"))
later(500, lambda: shot("2-password"))
later(300, lambda: a.show_words(words, "correct horse battery"))
later(500, lambda: shot("3-words"))
later(300, lambda: a.show_restore())
later(500, lambda: shot("4-restore"))
later(300, lambda: a.make_wallet(words, "correct horse battery", ttk.Button(root)))
later(12000, lambda: shot("5-wallet"))
later(300, lambda: a.body.winfo_children()[0].select(1))
later(500, lambda: shot("6-send"))
later(300, lambda: a.body.winfo_children()[0].select(2))
later(300, lambda: a.toggle_mining())
later(20000, lambda: shot("7-mining"))
later(300, lambda: a.toggle_mining())
later(300, lambda: a.body.winfo_children()[0].select(3))
later(500, lambda: shot("8-about"))
later(300, root.destroy)


def run(i=0):
    if i < len(steps):
        ms, fn = steps[i]

        def go():
            fn()
            run(i + 1)
        root.after(ms, go)


run()
root.mainloop()
print("done", out)
