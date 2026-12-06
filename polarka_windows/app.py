"""The window: a wallet that opens with a password, payments confirmed with it again, and mining in the pool."""

import json
import os
import queue
import secrets
import sys
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk

from polarka_agent import keys, tx
from polarka_agent.server import ServerError
from polarka_agent.wallet import Refused, Wallet, north, units

from . import IRONMINER_VERSION, __version__, miner, paths, poolapi, seal, texts

SERVER = "https://api.northboundwallet.org"
CHAIN = "main"
EVERYTHING = 10 ** 18          # a day's limit that never binds: each payment is confirmed by the human, with its own limit
WALLET_EVERY_MS = 120_000
MINER_EVERY_MS = 3_000
POOL_EVERY_MS = 60_000


class Worker:
    """One thread does every wallet and network call, in order; the window learns the outcome in its own thread."""

    def __init__(self, root):
        self.root, self.jobs, self.done = root, queue.Queue(), queue.Queue()
        threading.Thread(target=self._run, daemon=True).start()
        self._poll()

    def run(self, fn, ok=None, fail=None):
        self.jobs.put((fn, ok, fail))

    def _run(self):
        while True:
            fn, ok, fail = self.jobs.get()
            try:
                result = fn()
                self.done.put((ok, result, None))
            except Exception as e:          # handed to the window, which says what went wrong
                self.done.put((fail, None, e))

    def _poll(self):
        try:
            while True:
                cb, result, err = self.done.get_nowait()
                if err is None:
                    if cb:
                        cb(result)
                elif cb:
                    cb(err)
        except queue.Empty:
            pass
        self.root.after(100, self._poll)


class App:
    def __init__(self, root):
        self.root = root
        self.settings = paths.load_settings()
        self.t = texts.Texts(self.settings.get("lang"))
        self.worker = Worker(root)
        self.miner = miner.Miner()
        self.wallet = None
        self.address = None
        self.body = ttk.Frame(root, padding=16)
        self.body.pack(fill="both", expand=True)
        root.title(self.t("title"))
        root.geometry("820x600")
        root.minsize(700, 520)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.start()

    # ------------------------------------------------------------------------------------------ helpers

    def clear(self):
        for w in self.body.winfo_children():
            w.destroy()

    def heading(self, text):
        ttk.Label(self.body, text=text, font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(0, 10))

    def para(self, parent, text, width=740):
        lbl = ttk.Label(parent, text=text, wraplength=width, justify="left")
        lbl.pack(anchor="w", pady=4)
        return lbl

    def say_error(self, err):
        if isinstance(err, Refused):
            text = self.t.refusal(err.kind, str(err))
        elif isinstance(err, (ServerError, OSError)):
            text = self.t("server_down") + "\n\n(%s)" % err
        else:
            text = "%s: %s" % (type(err).__name__, err)
        messagebox.showerror(self.t("error"), text, parent=self.root)

    def busy(self, button):
        button.state(["disabled"])
        return lambda *a: button.state(["!disabled"])

    def wallet_file(self):
        return os.path.join(paths.wallet_dir(), "wallet.json")

    def switch_language(self):
        self.settings["lang"] = "en" if self.t.lang == "cs" else "cs"
        paths.save_settings(self.settings)
        self.t = texts.Texts(self.settings["lang"])
        self.root.title(self.t("title"))
        if self.wallet is None:
            self.start()
        else:
            self.show_main()

    # ------------------------------------------------------------------------------------------ the way in

    def start(self):
        if os.path.exists(self.wallet_file()):
            self.show_unlock()
        else:
            self.show_welcome()

    def show_welcome(self):
        self.clear()
        self.heading(self.t("title"))
        self.para(self.body, self.t("welcome"))
        row = ttk.Frame(self.body)
        row.pack(anchor="w", pady=16)
        ttk.Button(row, text=self.t("new_wallet"), command=lambda: self.show_password("new")).pack(side="left", padx=(0, 8))
        ttk.Button(row, text=self.t("restore_wallet"), command=self.show_restore).pack(side="left")
        ttk.Button(self.body, text=self.t("language"), command=self.switch_language).pack(anchor="w", pady=(20, 0))

    def password_fields(self, parent):
        form = ttk.Frame(parent)
        form.pack(anchor="w", pady=6)
        ttk.Label(form, text=self.t("password")).grid(row=0, column=0, sticky="w", padx=(0, 8), pady=3)
        p1 = ttk.Entry(form, show="•", width=32)
        p1.grid(row=0, column=1, pady=3)
        ttk.Label(form, text=self.t("password_again")).grid(row=1, column=0, sticky="w", padx=(0, 8), pady=3)
        p2 = ttk.Entry(form, show="•", width=32)
        p2.grid(row=1, column=1, pady=3)
        self.para(parent, self.t("password_note"))
        return p1, p2

    def checked_password(self, p1, p2):
        a, b = p1.get(), p2.get()
        if a != b:
            messagebox.showerror(self.t("error"), self.t("passwords_differ"), parent=self.root)
            return None
        if len(a) < seal.MIN_PASSWORD:
            messagebox.showerror(self.t("error"), self.t("password_short"), parent=self.root)
            return None
        return a

    def show_password(self, mode):
        self.clear()
        self.heading(self.t("new_wallet"))
        p1, p2 = self.password_fields(self.body)
        p1.focus_set()

        def go():
            pw = self.checked_password(p1, p2)
            if pw is not None:
                self.show_words(keys.new_words(24), pw)
        row = ttk.Frame(self.body)
        row.pack(anchor="w", pady=12)
        ttk.Button(row, text=self.t("back"), command=self.show_welcome).pack(side="left", padx=(0, 8))
        ttk.Button(row, text=self.t("continue"), command=go).pack(side="left")

    def show_words(self, words, pw):
        self.clear()
        self.heading(self.t("words_title"))
        self.para(self.body, self.t("words_note"))
        grid = ttk.Frame(self.body, padding=8)
        grid.pack(anchor="w", pady=8)
        for i, w in enumerate(words.split()):
            ttk.Label(grid, text="%2d. %s" % (i + 1, w), font=("Consolas", 12), width=16).grid(row=i % 6, column=i // 6, sticky="w", padx=6, pady=2)
        done = tk.BooleanVar(value=False)
        go = ttk.Button(self.body, text=self.t("continue"), command=lambda: self.show_verify(words, pw))
        go.state(["disabled"])
        ttk.Checkbutton(self.body, text=self.t("words_written"), variable=done,
                        command=lambda: go.state(["!disabled"] if done.get() else ["disabled"])).pack(anchor="w", pady=6)
        row = ttk.Frame(self.body)
        row.pack(anchor="w", pady=8)
        ttk.Button(row, text=self.t("back"), command=self.show_welcome).pack(side="left", padx=(0, 8))
        go.pack(in_=row, side="left")

    def show_verify(self, words, pw):
        self.clear()
        self.heading(self.t("verify_title"))
        listed = words.split()
        a, b = sorted(secrets.SystemRandom().sample(range(len(listed)), 2))
        self.para(self.body, self.t("verify_note", a=a + 1, b=b + 1))
        form = ttk.Frame(self.body)
        form.pack(anchor="w", pady=6)
        entries = []
        for r, n in enumerate((a, b)):
            ttk.Label(form, text=self.t("word_n", n=n + 1)).grid(row=r, column=0, sticky="w", padx=(0, 8), pady=3)
            e = ttk.Entry(form, width=24)
            e.grid(row=r, column=1, pady=3)
            entries.append(e)
        entries[0].focus_set()

        def go():
            if [e.get().strip().lower() for e in entries] != [listed[a], listed[b]]:
                messagebox.showerror(self.t("error"), self.t("verify_wrong"), parent=self.root)
                return
            self.make_wallet(words, pw, button)
        row = ttk.Frame(self.body)
        row.pack(anchor="w", pady=12)
        ttk.Button(row, text=self.t("back"), command=lambda: self.show_words(words, pw)).pack(side="left", padx=(0, 8))
        button = ttk.Button(row, text=self.t("continue"), command=go)
        button.pack(side="left")

    def show_restore(self):
        self.clear()
        self.heading(self.t("restore_title"))
        self.para(self.body, self.t("restore_note"))
        box = tk.Text(self.body, height=4, width=80, wrap="word", font=("Consolas", 11))
        box.pack(anchor="w", pady=6)
        box.focus_set()
        p1, p2 = self.password_fields(self.body)

        def go():
            words = " ".join(box.get("1.0", "end").lower().split())
            wrong = keys.check_words(words)
            if wrong:
                messagebox.showerror(self.t("error"), self.t("words_bad", why=wrong), parent=self.root)
                return
            pw = self.checked_password(p1, p2)
            if pw is not None:
                self.make_wallet(words, pw, button)
        row = ttk.Frame(self.body)
        row.pack(anchor="w", pady=12)
        ttk.Button(row, text=self.t("back"), command=self.show_welcome).pack(side="left", padx=(0, 8))
        button = ttk.Button(row, text=self.t("continue"), command=go)
        button.pack(side="left")

    def make_wallet(self, words, pw, button):
        again = self.busy(button)

        def work():
            Wallet.create(paths.wallet_dir(), CHAIN, SERVER, words=words, seal=seal.sealer(pw))
            return Wallet(paths.wallet_dir(), unseal=seal.unsealer(pw))

        def fail(err):
            again()
            self.say_error(err)
        self.worker.run(work, self.opened, fail)

    def show_unlock(self):
        self.clear()
        self.heading(self.t("unlock_title"))
        form = ttk.Frame(self.body)
        form.pack(anchor="w", pady=6)
        ttk.Label(form, text=self.t("password")).grid(row=0, column=0, padx=(0, 8))
        pw = ttk.Entry(form, show="•", width=32)
        pw.grid(row=0, column=1)
        pw.focus_set()
        status = ttk.Label(self.body, text="")
        status.pack(anchor="w", pady=6)

        def go(*a):
            again = self.busy(button)
            status.configure(text=self.t("working"))
            given = pw.get()

            def fail(err):
                again()
                status.configure(text="")
                if isinstance(err, Refused) and err.kind == "PASSWORD":
                    messagebox.showerror(self.t("error"), self.t("wrong_password"), parent=self.root)
                else:
                    self.say_error(err)
            self.worker.run(lambda: Wallet(paths.wallet_dir(), unseal=seal.unsealer(given)), self.opened, fail)
        pw.bind("<Return>", go)
        button = ttk.Button(self.body, text=self.t("unlock"), command=go)
        button.pack(anchor="w", pady=6)
        ttk.Button(self.body, text=self.t("language"), command=self.switch_language).pack(anchor="w", pady=(20, 0))

    def opened(self, wallet):
        self.wallet = wallet
        self.address = wallet.account.address(0, 0)       # the address mining pays to and the one shown first
        self.show_main()

    # ------------------------------------------------------------------------------------------ the main window

    def show_main(self):
        self.clear()
        book = ttk.Notebook(self.body)
        book.pack(fill="both", expand=True)
        for name, build in (("tab_wallet", self.build_wallet), ("tab_send", self.build_send),
                            ("tab_mine", self.build_mine), ("tab_about", self.build_about)):
            frame = ttk.Frame(book, padding=12)
            book.add(frame, text=self.t(name))
            build(frame)
        self.refresh_wallet()
        if not getattr(self, "_loops", False):        # the miner and pool loops run once, whatever is rebuilt
            self._loops = True
            self.tick_miner()
            self.refresh_pool()

    # wallet

    def build_wallet(self, f):
        row = ttk.Frame(f)
        row.pack(anchor="w", fill="x")
        ttk.Label(row, text=self.t("address") + ":").pack(side="left")
        self.addr_var = tk.StringVar(value=self.address)
        ttk.Entry(row, textvariable=self.addr_var, width=72, state="readonly", font=("Consolas", 10)).pack(side="left", padx=6)
        ttk.Button(row, text=self.t("copy"), command=lambda: self.copy(self.addr_var.get())).pack(side="left")
        ttk.Button(f, text=self.t("new_address"), command=self.new_address).pack(anchor="w", pady=6)
        grid = ttk.Frame(f)
        grid.pack(anchor="w", pady=8)
        self.balance_vars = {}
        for r, key in enumerate(("balance", "unripe", "set_aside", "height")):
            ttk.Label(grid, text=self.t(key) + ":").grid(row=r, column=0, sticky="w", padx=(0, 12), pady=2)
            v = tk.StringVar(value="…")
            ttk.Label(grid, textvariable=v, font=("Segoe UI", 11, "bold" if key == "balance" else "normal")).grid(row=r, column=1, sticky="w")
            self.balance_vars[key] = v
        self.refresh_button = ttk.Button(f, text=self.t("refresh"), command=self.refresh_wallet)
        self.refresh_button.pack(anchor="w", pady=4)
        ttk.Label(f, text=self.t("history")).pack(anchor="w", pady=(10, 2))
        cols = ("time", "amount", "conf", "kind")
        self.hist = ttk.Treeview(f, columns=cols, show="headings", height=9)
        for c, key, w in zip(cols, ("col_time", "col_amount", "col_conf", "col_kind"), (150, 170, 100, 160)):
            self.hist.heading(c, text=self.t(key))
            self.hist.column(c, width=w, anchor="e" if c in ("amount", "conf") else "w")
        self.hist.pack(fill="both", expand=True)

    def copy(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)

    def new_address(self):
        self.worker.run(self.wallet.fresh_address, lambda a: self.addr_var.set(a), self.say_error)

    def refresh_wallet(self):
        if self.wallet is None:
            return

        def work():
            return self.wallet.balance(), self.wallet.history(most=100)

        def ok(result):
            b, h = result
            self.balance_vars["balance"].set("%s NORTH" % north(b["spendable"]))
            self.balance_vars["unripe"].set("%s NORTH" % north(b["unripe"]))
            self.balance_vars["set_aside"].set("%s NORTH" % north(b["set_aside"]))
            self.balance_vars["height"].set(str(b["height"]))
            self.spendable = b["spendable"]
            if hasattr(self, "avail_var"):
                self.avail_var.set(self.t("send_available", n=north(b["spendable"])))
            self.hist.delete(*self.hist.get_children())
            for line in h["lines"]:
                when = time.strftime("%d.%m.%Y %H:%M", time.localtime(line["time"])) if line.get("time") else self.t("waiting")
                kind = self.t("kind_reward") if line.get("reward") else (self.t("kind_in") if line["net"] >= 0 else self.t("kind_out"))
                amount = ("+" if line["net"] >= 0 else "-") + north(abs(line["net"]))
                self.hist.insert("", "end", values=(when, amount, line["confirmations"], kind))

        def fail(err):
            for v in self.balance_vars.values():
                if v.get() == "…":
                    v.set("?")
            if not isinstance(err, (ServerError, OSError)):
                self.say_error(err)
        self.worker.run(work, ok, fail)
        if getattr(self, "_wallet_timer", None):
            self.root.after_cancel(self._wallet_timer)
        self._wallet_timer = self.root.after(WALLET_EVERY_MS, self.refresh_wallet)

    # send

    def build_send(self, f):
        form = ttk.Frame(f)
        form.pack(anchor="w", pady=6)
        ttk.Label(form, text=self.t("send_to")).grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        self.to_entry = ttk.Entry(form, width=72, font=("Consolas", 10))
        self.to_entry.grid(row=0, column=1, pady=4)
        ttk.Label(form, text=self.t("send_amount")).grid(row=1, column=0, sticky="w", padx=(0, 8), pady=4)
        self.amount_entry = ttk.Entry(form, width=24)
        self.amount_entry.grid(row=1, column=1, sticky="w", pady=4)
        self.avail_var = tk.StringVar(value="")
        ttk.Label(f, textvariable=self.avail_var).pack(anchor="w", pady=4)
        self.prepare_button = ttk.Button(f, text=self.t("send_prepare"), command=self.prepare_payment)
        self.prepare_button.pack(anchor="w", pady=8)

    def prepare_payment(self):
        to = self.to_entry.get().strip()
        try:
            keys.script_for_address(CHAIN, to)
        except keys.BadInput as e:
            messagebox.showerror(self.t("error"), self.t("bad_address", why=e), parent=self.root)
            return
        try:
            amount = units(self.amount_entry.get().strip().replace(",", "."))
            if amount <= 0:
                raise Refused("AMOUNT", "nothing")
        except Refused:
            messagebox.showerror(self.t("error"), self.t("bad_amount"), parent=self.root)
            return
        again = self.busy(self.prepare_button)
        wide = {"per_payment": EVERYTHING, "per_day": EVERYTHING, "fee_rate": tx.DEFAULT_FEE_RATE, "allow": None}

        def ok(dry):
            again()
            self.confirm_payment(to, amount, dry)

        def fail(err):
            again()
            self.say_error(err)
        self.worker.run(lambda: self.wallet.pay([(to, amount)], dry_run=True, limits=wide), ok, fail)

    def confirm_payment(self, to, amount, dry):
        total = units(dry["sent"]) + units(dry["fee"])
        win = tk.Toplevel(self.root)
        win.title(self.t("confirm_title"))
        win.transient(self.root)
        win.grab_set()
        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=self.t("confirm_text", sent=dry["sent"], to=to, fee=dry["fee"], total=north(total)),
                  justify="left", font=("Segoe UI", 10)).pack(anchor="w")
        pw = ttk.Entry(frame, show="•", width=32)
        pw.pack(anchor="w", pady=10)
        pw.focus_set()
        row = ttk.Frame(frame)
        row.pack(anchor="e")

        def send():
            given = pw.get()
            win.destroy()
            # the password is checked again here: whoever finds the program open cannot pay without it
            confirmed = {"per_payment": total, "per_day": EVERYTHING, "fee_rate": tx.DEFAULT_FEE_RATE, "allow": None}

            def work():
                self.check_password(given)
                return self.wallet.pay([(to, amount)], limits=confirmed)

            def ok(done):
                if done.get("state") == "handed":
                    messagebox.showinfo(self.t("confirm_title"), self.t("sent_ok", txid=done["id"]), parent=self.root)
                    self.to_entry.delete(0, "end")
                    self.amount_entry.delete(0, "end")
                else:
                    messagebox.showwarning(self.t("confirm_title"), self.t("sent_state", state=done.get("state"), note=done.get("note") or ""), parent=self.root)
                self.refresh_wallet()
            self.worker.run(work, ok, self.say_error)
        ttk.Button(row, text=self.t("cancel"), command=win.destroy).pack(side="left", padx=6)
        ttk.Button(row, text=self.t("confirm_send"), command=send).pack(side="left")
        pw.bind("<Return>", lambda *a: send())

    def check_password(self, given):
        with open(self.wallet_file(), encoding="utf-8") as f:
            sealed = json.load(f)["sealed"]
        words = seal.unsealer(given)(sealed)
        if keys.Account.from_words(words, CHAIN).address(0, 0) != self.address:
            raise Refused("PASSWORD", "the password opens another wallet")

    # mining

    def build_mine(self, f):
        self.para(f, self.t("mine_note"), width=760)
        row = ttk.Frame(f)
        row.pack(anchor="w", pady=8)
        ttk.Label(row, text=self.t("mine_threads")).pack(side="left", padx=(0, 8))
        most = miner.threads_available()
        self.threads_var = tk.IntVar(value=min(most, max(1, int(self.settings.get("threads", max(1, most // 2))))))
        ttk.Spinbox(row, from_=1, to=most, textvariable=self.threads_var, width=5).pack(side="left")
        ttk.Label(row, text=" / %d" % most).pack(side="left")
        self.mine_button = ttk.Button(f, text=self.t("mine_stop") if self.miner.running() else self.t("mine_start"), command=self.toggle_mining)
        self.mine_button.pack(anchor="w", pady=6)
        grid = ttk.Frame(f)
        grid.pack(anchor="w", pady=6)
        self.mine_vars = {}
        for r, key in enumerate(("mine_rate", "mine_shares", "mine_pool")):
            ttk.Label(grid, text=self.t(key) + ":").grid(row=r, column=0, sticky="w", padx=(0, 12), pady=2)
            v = tk.StringVar(value="–")
            ttk.Label(grid, textvariable=v).grid(row=r, column=1, sticky="w")
            self.mine_vars[key] = v
        self.hint_var = tk.StringVar(value="")
        ttk.Label(f, textvariable=self.hint_var, foreground="#8a5a00", wraplength=760, justify="left").pack(anchor="w", pady=4)
        self.log = tk.Text(f, height=10, wrap="none", font=("Consolas", 9), state="disabled")
        self.log.pack(fill="both", expand=True)

    def toggle_mining(self):
        if self.miner.running():
            self.miner.stop()
            self.mine_button.configure(text=self.t("mine_start"))
            return
        try:
            threads = int(self.threads_var.get())
        except (tk.TclError, ValueError):
            threads = 1
        threads = max(1, min(miner.threads_available(), threads))
        self.settings["threads"] = threads
        paths.save_settings(self.settings)
        try:
            self.miner.start(self.address, threads)
        except FileNotFoundError as e:
            messagebox.showerror(self.t("error"), self.t("mine_no_miner", path=e), parent=self.root)
            return
        except OSError as e:
            messagebox.showerror(self.t("error"), self.t("mine_no_miner", path=e), parent=self.root)
            return
        self.mine_button.configure(text=self.t("mine_stop"))

    def tick_miner(self):
        if self.wallet is None or not hasattr(self, "log"):
            return
        running = self.miner.running()
        if hasattr(self, "mine_button"):
            self.mine_button.configure(text=self.t("mine_stop") if running else self.t("mine_start"))
        if running:
            def ok(s):
                if "hashrate" in s:
                    hs = s["hashrate"]
                    self.mine_vars["mine_rate"].set("%.2f kH/s" % (hs / 1000) if hs >= 1000 else "%.0f H/s" % hs)
                if "accepted" in s:
                    self.mine_vars["mine_shares"].set("%d / %d" % (s.get("accepted", 0), s.get("rejected", 0)))
            self.worker.run(self.miner.summary, ok, lambda e: None)
        else:
            self.mine_vars["mine_rate"].set("–")
        hints = [self.t("hint_large_pages") if "LARGE_PAGES" in self.miner.notices else None,
                 self.t("hint_no_pool") if "NO_POOL" in self.miner.notices else None]
        self.hint_var.set("\n".join(h for h in hints if h))
        lines = self.miner.recent(60)
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.insert("end", "\n".join(lines))
        self.log.see("end")
        self.log.configure(state="disabled")
        self.root.after(MINER_EVERY_MS, self.tick_miner)

    def refresh_pool(self):
        if self.wallet is None or not hasattr(self, "mine_vars"):
            return

        def ok(a):
            self.mine_vars["mine_pool"].set(self.t("pool_line", **a))
        self.worker.run(lambda: poolapi.account(self.address), ok, lambda e: None)
        self.root.after(POOL_EVERY_MS, self.refresh_pool)

    # about

    def build_about(self, f):
        self.para(f, self.t("about_text", version=__version__, server=SERVER, miner=IRONMINER_VERSION, folder=paths.data_dir()), width=760)
        row = ttk.Frame(f)
        row.pack(anchor="w", pady=10)
        ttk.Button(row, text=self.t("open_folder"), command=self.open_folder).pack(side="left", padx=(0, 8))
        ttk.Button(row, text=self.t("website"), command=lambda: webbrowser.open("https://polarka.org")).pack(side="left", padx=(0, 8))
        ttk.Button(row, text=self.t("language"), command=self.switch_language).pack(side="left")

    def open_folder(self):
        folder = paths.data_dir()
        if sys.platform == "win32":
            os.startfile(folder)
        else:
            webbrowser.open("file://" + folder)

    # ------------------------------------------------------------------------------------------ closing

    def close(self):
        if self.miner.running():
            if not messagebox.askokcancel(self.t("title"), self.t("close_mining"), parent=self.root):
                return
            self.miner.stop()
        self.root.destroy()


def main():
    root = tk.Tk()
    try:
        ttk.Style().theme_use("vista" if sys.platform == "win32" else "clam")
    except tk.TclError:
        pass
    App(root)
    root.mainloop()
