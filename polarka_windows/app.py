"""The window: a wallet that opens with a password, payments confirmed with it again, and mining in the pool."""

import json
import os
import queue
import secrets
import sys
import threading
import time
import tkinter as tk
import traceback
import webbrowser
from tkinter import messagebox, ttk

from polarka_agent import keys, tx
from polarka_agent.server import ServerError
from polarka_agent.wallet import Refused, Wallet, north, units

from . import IRONMINER_VERSION, __version__, miner, money, paths, poolapi, seal, texts

SERVER = "https://api.northboundwallet.org"
CHAIN = "main"
EVERYTHING = 10 ** 18          # a day's limit that never binds: each payment is confirmed by the human, with its own limit
WALLET_EVERY_MS = 120_000
MINER_EVERY_MS = 3_000
POOL_EVERY_MS = 60_000
MUTEX_NAME = "PolarkaWindows"  # also in build/polarka.iss (AppMutex), with its Global\\ twin for other users' sessions


def log_error(where, exc_info=None):
    """Errors of a windowed program have nowhere to go; they go to polarka-errors.log in the data folder."""
    text = "".join(traceback.format_exception(*exc_info)) if exc_info else traceback.format_exc()
    try:
        os.makedirs(paths.data_dir(), exist_ok=True)
        with open(os.path.join(paths.data_dir(), "polarka-errors.log"), "a", encoding="utf-8") as f:
            f.write("%s %s\n%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), where, text))
    except OSError:
        pass


class Worker:
    """One thread does every wallet and network call, in order; the window learns the outcome in its own thread.
    A callback that fails is written to the error log; it never stops the delivery of later results."""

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
                self.done.put((ok, result))
            except Exception as e:          # handed to the window, which says what went wrong
                self.done.put((fail, e))

    def _poll(self):
        try:
            while True:
                try:
                    cb, value = self.done.get_nowait()
                except queue.Empty:
                    break
                if cb is None:
                    continue
                try:
                    cb(value)
                except Exception:
                    log_error("callback")
        finally:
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
        self.sending = False
        self._summary_pending = False
        self._stopping = False
        self.body = ttk.Frame(root, padding=16)
        self.body.pack(fill="both", expand=True)
        root.title(self.t("title"))
        root.geometry("840x620")
        root.minsize(720, 540)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.start()

    # ------------------------------------------------------------------------------------------ helpers

    def clear(self):
        for w in self.body.winfo_children():
            w.destroy()

    def heading(self, text):
        ttk.Label(self.body, text=text, font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(0, 10))

    def para(self, parent, text, width=760):
        lbl = ttk.Label(parent, text=text, wraplength=width, justify="left")
        lbl.pack(anchor="w", pady=4)
        return lbl

    def error_text(self, err):
        if isinstance(err, Refused):
            return self.t.refusal(err.kind, str(err))
        if isinstance(err, ServerError):
            return self.t("server_down") + "\n\n(%s)" % err
        if isinstance(err, OSError):
            return self.t("local_error", why=err)
        return "%s: %s" % (type(err).__name__, err)

    def say_error(self, err, parent=None):
        messagebox.showerror(self.t("error"), self.error_text(err), parent=parent or self.root)

    @staticmethod
    def alive(widget):
        try:
            return bool(widget.winfo_exists())
        except tk.TclError:
            return False

    def busy(self, button):
        button.state(["disabled"])

        def again(*a):
            if self.alive(button):
                button.state(["!disabled"])
        return again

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
        ttk.Button(row, text=self.t("new_wallet"), command=self.show_password).pack(side="left", padx=(0, 8))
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

    def show_password(self):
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
        row = ttk.Frame(self.body)
        go = ttk.Button(row, text=self.t("continue"), command=lambda: self.show_verify(words, pw))
        go.state(["disabled"])
        ttk.Checkbutton(self.body, text=self.t("words_written"), variable=done,
                        command=lambda: go.state(["!disabled"] if done.get() else ["disabled"])).pack(anchor="w", pady=6)
        row.pack(anchor="w", pady=8)
        ttk.Button(row, text=self.t("back"), command=self.show_welcome).pack(side="left", padx=(0, 8))
        go.pack(side="left")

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
        row = ttk.Frame(self.body)
        row.pack(anchor="w", pady=12)
        ttk.Button(row, text=self.t("back"), command=lambda: self.show_words(words, pw)).pack(side="left", padx=(0, 8))
        button = ttk.Button(row, text=self.t("continue"))
        button.pack(side="left")

        def go():
            if [e.get().strip().lower() for e in entries] != [listed[a], listed[b]]:
                messagebox.showerror(self.t("error"), self.t("verify_wrong"), parent=self.root)
                return
            self.make_wallet(words, pw, button)
        button.configure(command=go)

    def show_restore(self):
        self.clear()
        self.heading(self.t("restore_title"))
        self.para(self.body, self.t("restore_note"))
        box = tk.Text(self.body, height=4, width=80, wrap="word", font=("Consolas", 11))
        box.pack(anchor="w", pady=6)
        box.focus_set()
        p1, p2 = self.password_fields(self.body)
        row = ttk.Frame(self.body)
        row.pack(anchor="w", pady=12)
        ttk.Button(row, text=self.t("back"), command=self.start).pack(side="left", padx=(0, 8))
        button = ttk.Button(row, text=self.t("continue"))
        button.pack(side="left")

        def go():
            words = " ".join(box.get("1.0", "end").lower().split())
            wrong = keys.check_words(words)
            if wrong:
                messagebox.showerror(self.t("error"), self.t("words_bad", why=wrong), parent=self.root)
                return
            pw = self.checked_password(p1, p2)
            if pw is not None:
                self.make_wallet(words, pw, button)
        button.configure(command=go)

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
        button = ttk.Button(self.body, text=self.t("unlock"))
        button.pack(anchor="w", pady=6)

        def go(*a):
            if button.instate(["disabled"]):
                return
            again = self.busy(button)
            status.configure(text=self.t("working"))
            given = pw.get()

            def work():
                with open(self.wallet_file(), encoding="utf-8") as f:
                    if "sealed" not in json.load(f):
                        raise Refused("PLAIN", "the wallet file is not sealed")
                return Wallet(paths.wallet_dir(), unseal=seal.unsealer(given))

            def fail(err):
                again()
                if self.alive(status):
                    status.configure(text="")
                if isinstance(err, Refused) and err.kind == "PASSWORD":
                    messagebox.showerror(self.t("error"), self.t("wrong_password"), parent=self.root)
                elif isinstance(err, Refused) and err.kind == "PLAIN":
                    messagebox.showerror(self.t("error"), self.t("plain_wallet"), parent=self.root)
                else:
                    self.say_error(err)
            self.worker.run(work, self.opened, fail)
        button.configure(command=go)
        pw.bind("<Return>", go)
        ttk.Button(self.body, text=self.t("forgot"), command=self.forgot).pack(anchor="w", pady=(16, 0))
        ttk.Button(self.body, text=self.t("language"), command=self.switch_language).pack(anchor="w", pady=(8, 0))

    def forgot(self):
        """The old wallet folder is set aside, never deleted; the wallet comes back from its words."""
        aside = paths.wallet_dir() + ".old-" + time.strftime("%Y%m%d-%H%M%S")
        if not messagebox.askokcancel(self.t("forgot"), self.t("forgot_confirm", folder=aside), parent=self.root):
            return
        try:
            os.rename(paths.wallet_dir(), aside)
        except OSError as e:
            self.say_error(e)
            return
        self.show_restore()

    def opened(self, wallet):
        self.wallet = wallet
        self.address = wallet.account.address(0, 0)       # the address mining pays to and the one shown first

        def mark_first():
            # address 0 is the mining and first receiving address; "New receiving address" gives the next one
            if int(wallet._state().get("handed", 0)) == 0:
                wallet.fresh_address()
        self.worker.run(mark_first)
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
        row2 = ttk.Frame(f)
        row2.pack(anchor="w", pady=4, fill="x")
        ttk.Button(row2, text=self.t("refresh"), command=self.refresh_wallet).pack(side="left")
        self.wallet_status = tk.StringVar(value="")
        ttk.Label(row2, textvariable=self.wallet_status, wraplength=600, justify="left").pack(side="left", padx=10)
        ttk.Label(f, text=self.t("history")).pack(anchor="w", pady=(10, 2))
        self.history_note = tk.StringVar(value="")
        ttk.Label(f, textvariable=self.history_note, wraplength=760, justify="left").pack(anchor="w")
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
        """Balance and movements are two jobs: when the server cannot sum up the movements, the balance still shows.
        A refresh never opens a dialog; what went wrong is written beside the button."""
        if self.wallet is None:
            return

        def balance_ok(b):
            self.balance_vars["balance"].set("%s NORTH" % north(b["spendable"]))
            self.balance_vars["unripe"].set("%s NORTH" % north(b["unripe"]))
            self.balance_vars["set_aside"].set("%s NORTH" % north(b["set_aside"]))
            self.balance_vars["height"].set(str(b["height"]))
            if hasattr(self, "avail_var"):
                self.avail_var.set(self.t("send_available", n=north(b["spendable"])))
            self.wallet_status.set(self.t("updated", when=time.strftime("%H:%M:%S")))

        def balance_fail(err):
            for v in self.balance_vars.values():
                if v.get() == "…":
                    v.set("?")
            self.wallet_status.set(self.error_text(err))

        def history_ok(h):
            self.history_note.set("")
            self.hist.delete(*self.hist.get_children())
            for line in h["lines"]:
                when = time.strftime("%d.%m.%Y %H:%M", time.localtime(line["time"])) if line.get("time") else self.t("waiting")
                kind = self.t("kind_reward") if line.get("reward") else (self.t("kind_in") if line["net"] >= 0 else self.t("kind_out"))
                amount = ("+" if line["net"] >= 0 else "-") + north(abs(line["net"]))
                self.hist.insert("", "end", values=(when, amount, line["confirmations"], kind))

        def history_fail(err):
            if isinstance(err, Refused) and err.kind == "TOO_MANY_ADDRESSES":
                self.history_note.set(self.t("history_too_many"))
            else:
                self.history_note.set(self.error_text(err))
        self.worker.run(self.wallet.balance, balance_ok, balance_fail)
        self.worker.run(lambda: self.wallet.history(most=100), history_ok, history_fail)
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
        self.send_status = tk.StringVar(value=self.t("sending") if self.sending else "")
        ttk.Label(f, textvariable=self.send_status).pack(anchor="w")
        if self.sending:
            self.prepare_button.state(["disabled"])

    def prepare_payment(self):
        if self.sending:
            return
        to = self.to_entry.get().strip()
        try:
            keys.script_for_address(CHAIN, to)
        except keys.BadInput as e:
            messagebox.showerror(self.t("error"), self.t("bad_address", why=e), parent=self.root)
            return
        try:
            amount = money.parse_amount(self.amount_entry.get())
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
        note = ttk.Label(frame, text="")
        note.pack(anchor="w")
        row = ttk.Frame(frame)
        row.pack(anchor="e")
        send_button = ttk.Button(row, text=self.t("confirm_send"))
        cancel_button = ttk.Button(row, text=self.t("cancel"))
        state = {"checking": False, "cancelled": False}

        def cancel():
            if state["checking"]:
                return          # while the password is checked the payment can no longer be called off half way
            state["cancelled"] = True
            win.destroy()

        def send(*a):
            if state["checking"] or state["cancelled"]:
                return
            state["checking"] = True
            send_button.state(["disabled"])
            cancel_button.state(["disabled"])
            note.configure(text=self.t("working"))
            given = pw.get()

            def checked(_):
                # the password fits: the dialog closes and the payment goes, limited to the total that was shown.
                # A dialog that is gone was called off, and then nothing is paid (review of the fixes, 6 December).
                if state["cancelled"] or not self.alive(win):
                    return
                win.destroy()
                self.pay(to, amount, total)

            def wrong(err):
                state["checking"] = False
                if state["cancelled"] or not self.alive(win):
                    return
                send_button.state(["!disabled"])
                cancel_button.state(["!disabled"])
                note.configure(text="")
                self.say_error(err, parent=win)
            self.worker.run(lambda: self.check_password(given), checked, wrong)
        send_button.configure(command=send)
        cancel_button.configure(command=cancel)
        win.protocol("WM_DELETE_WINDOW", cancel)
        cancel_button.pack(side="left", padx=6)
        send_button.pack(side="left")
        pw.bind("<Return>", send)

    def pay(self, to, amount, total):
        confirmed = {"per_payment": total, "per_day": EVERYTHING, "fee_rate": tx.DEFAULT_FEE_RATE, "allow": None}
        self.sending = True
        self.prepare_button.state(["disabled"])
        self.send_status.set(self.t("sending"))

        def done():
            self.sending = False
            if self.alive(self.prepare_button):
                self.prepare_button.state(["!disabled"])
                self.send_status.set("")

        def ok(result):
            done()
            state, txid, note = result.get("state"), result.get("id"), result.get("note") or ""
            if state == "handed":
                messagebox.showinfo(self.t("confirm_title"), self.t("sent_ok", txid=txid), parent=self.root)
                if self.alive(self.to_entry):
                    self.to_entry.delete(0, "end")
                    self.amount_entry.delete(0, "end")
            elif state == "unknown":
                messagebox.showwarning(self.t("confirm_title"), self.t("sent_unknown", txid=txid), parent=self.root)
            elif state == "kept":
                messagebox.showwarning(self.t("confirm_title"), self.t("sent_kept", note=note), parent=self.root)
            else:
                messagebox.showwarning(self.t("confirm_title"), self.t("sent_other", state=state, note=note), parent=self.root)
            self.refresh_wallet()

        def fail(err):
            done()
            self.say_error(err)
            self.refresh_wallet()
        self.worker.run(lambda: self.wallet.pay([(to, amount)], limits=confirmed), ok, fail)

    def check_password(self, given):
        with open(self.wallet_file(), encoding="utf-8") as f:
            sealed = json.load(f)["sealed"]
        words = seal.unsealer(given)(sealed)
        if keys.Account.from_words(words, CHAIN).address(0, 0) != self.address:
            raise Refused("PASSWORD", "the password opens another wallet")
        return True

    # mining

    def build_mine(self, f):
        self.para(f, self.t("mine_note"), width=780)
        row = ttk.Frame(f)
        row.pack(anchor="w", pady=8)
        ttk.Label(row, text=self.t("mine_threads")).pack(side="left", padx=(0, 8))
        most = miner.threads_available()
        try:
            wanted = int(self.settings.get("threads", max(1, most // 2)))
        except (TypeError, ValueError):
            wanted = max(1, most // 2)
        self.threads_var = tk.IntVar(value=min(most, max(1, wanted)))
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
        ttk.Label(f, textvariable=self.hint_var, foreground="#8a5a00", wraplength=780, justify="left").pack(anchor="w", pady=4)
        self.log = tk.Text(f, height=10, wrap="none", font=("Consolas", 9), state="disabled")
        self.log.pack(fill="both", expand=True)

    def toggle_mining(self):
        if self._stopping:
            return
        if self.miner.running():
            # stopping can take seconds; it happens beside the window, not in it
            self._stopping = True
            self.mine_button.state(["disabled"])

            def stop():
                try:
                    self.miner.stop()
                finally:
                    self._stopping = False
            threading.Thread(target=stop, daemon=True).start()
            return
        try:
            threads = int(self.threads_var.get())
        except (tk.TclError, ValueError):
            threads = 1
        threads = max(1, min(miner.threads_available(), threads))
        self.settings["threads"] = threads
        try:
            paths.save_settings(self.settings)
        except OSError:
            pass
        try:
            self.miner.start(self.address, threads)
        except OSError as e:
            messagebox.showerror(self.t("error"), self.t("mine_no_miner", path=e), parent=self.root)
            return
        self.mine_button.configure(text=self.t("mine_stop"))

    def tick_miner(self):
        try:
            self._tick_miner()
        except Exception:
            log_error("tick_miner")
        self.root.after(MINER_EVERY_MS, self.tick_miner)

    def _tick_miner(self):
        if self.wallet is None or not hasattr(self, "log") or not self.alive(self.log):
            return
        running = self.miner.running()
        if not self._stopping:
            self.mine_button.state(["!disabled"])
            self.mine_button.configure(text=self.t("mine_stop") if running else self.t("mine_start"))
        if running and not self._summary_pending:
            self._summary_pending = True

            def ok(s):
                self._summary_pending = False
                if "hashrate" in s:
                    hs = s["hashrate"]
                    self.mine_vars["mine_rate"].set("%.2f kH/s" % (hs / 1000) if hs >= 1000 else "%.0f H/s" % hs)
                if "accepted" in s:
                    self.mine_vars["mine_shares"].set("%d / %d" % (s.get("accepted", 0), s.get("rejected", 0)))

            def read():
                try:
                    s = self.miner.summary()
                except Exception:
                    s = {}
                self.worker.done.put((ok, s))       # always answers, so the next reading is asked for
            # its own thread: a miner that does not answer must not hold up a payment behind it
            threading.Thread(target=read, daemon=True).start()
        elif not running:
            self.mine_vars["mine_rate"].set("–")
        hints = []
        ended = self.miner.ended_by_itself()
        if ended is not None:
            hints.append(self.t("mine_ended", code=ended))
        for key, hint in (("LARGE_PAGES", "hint_large_pages"), ("NO_POOL", "hint_no_pool"), ("PORT_BUSY", "hint_port_busy")):
            if key in self.miner.notices:
                hints.append(self.t(hint))
        self.hint_var.set("\n".join(hints))
        lines = self.miner.recent(60)
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.insert("end", "\n".join(lines))
        self.log.see("end")
        self.log.configure(state="disabled")

    def refresh_pool(self):
        if self.wallet is not None and hasattr(self, "mine_vars"):
            def ok(a):
                if self.alive(self.log):
                    self.mine_vars["mine_pool"].set(self.t("pool_line", **a))
            address = self.address
            threading.Thread(target=self._pool_read, args=(address, ok), daemon=True).start()
        self.root.after(POOL_EVERY_MS, self.refresh_pool)

    def _pool_read(self, address, ok):
        try:
            self.worker.done.put((ok, poolapi.account(address)))
        except Exception:
            pass                # the pool's answer is a nicety; without it the line stays as it was

    # about

    def build_about(self, f):
        self.para(f, self.t("about_text", version=__version__, server=SERVER, miner=IRONMINER_VERSION, folder=paths.data_dir()), width=780)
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
        if self.sending and not messagebox.askokcancel(self.t("title"), self.t("close_sending"), parent=self.root):
            return
        if self.miner.running():
            if not messagebox.askokcancel(self.t("title"), self.t("close_mining"), parent=self.root):
                return
            self.miner.stop()
        self.root.destroy()


def single_instance():
    """True when no other Polarka runs in this Windows session (a named mutex, which the installer also checks)."""
    if sys.platform != "win32":
        return True
    import ctypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateMutexW.restype = ctypes.c_void_p
    k.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    global _MUTEX, _GLOBAL_MUTEX
    _MUTEX = k.CreateMutexW(None, 0, MUTEX_NAME)
    first = ctypes.get_last_error() != 183         # ERROR_ALREADY_EXISTS: another Polarka in this session
    # the installer also looks for Global\PolarkaWindows, so that it waits for a Polarka of another signed-in user
    _GLOBAL_MUTEX = k.CreateMutexW(None, 0, "Global\\" + MUTEX_NAME)
    return first


def main():
    root = tk.Tk()
    try:
        ttk.Style().theme_use("vista" if sys.platform == "win32" else "clam")
    except tk.TclError:
        pass
    if not single_instance():
        root.withdraw()
        messagebox.showinfo("Polarka", texts.Texts(paths.load_settings().get("lang"))("already_running"))
        root.destroy()
        return
    root.report_callback_exception = lambda *a: log_error("tk", a)
    App(root)
    root.mainloop()
