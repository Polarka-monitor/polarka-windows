import os
import sys

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
vendor = os.path.join(here, "vendor")
if os.path.isdir(vendor) and vendor not in sys.path:
    sys.path.insert(0, vendor)


def selftest(report):
    """Checks the built program without a window: the word list, sealing with DPAPI, IronMiner beside it."""
    import json
    import subprocess
    import tempfile

    from polarka_agent import keys
    from polarka_agent.wallet import Wallet
    from polarka_windows import miner, seal

    out = {}
    words = keys.new_words(24)
    out["words"] = not keys.check_words(words)
    folder = os.path.join(tempfile.mkdtemp(), "wallet")
    Wallet.create(folder, "main", "https://api.northboundwallet.org", words=words, seal=seal.sealer("selftest password"))
    w = Wallet(folder, unseal=seal.unsealer("selftest password"))
    out["seal"] = w.account.address(0, 0) == keys.Account.from_words(words, "main").address(0, 0)
    # the wallet's files as the program writes them on this system: the lock, and a journal read back
    with w:
        pass
    with w:
        pass
    w._note({"event": "signed", "txid": "aa", "t": 1})
    w._note({"event": "signed", "txid": "bb", "t": 2})
    with open(os.path.join(folder, "journal.jsonl"), "rb") as f:
        raw = f.read()
    out["files"] = sorted(w._journal()) == ["aa", "bb"] and b"\r" not in raw
    try:
        Wallet(folder, unseal=seal.unsealer("another password"))
        out["wrong_password_refused"] = False
    except Exception as e:
        out["wrong_password_refused"] = getattr(e, "kind", None) == "PASSWORD"
    path = miner.miner_path()
    out["miner"] = os.path.isfile(path)
    if out["miner"]:
        try:
            r = subprocess.run([path, "--version"], capture_output=True, timeout=20,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            out["miner_version"] = (r.stdout + r.stderr).decode("utf-8", "replace").strip().splitlines()[:2]
        except (OSError, subprocess.TimeoutExpired) as e:
            out["miner_version"] = "cannot run: %s" % e
    out["miner_runs"] = isinstance(out.get("miner_version"), list) and any("IronMiner" in x for x in out["miner_version"])
    out["ok"] = all(out[k] is True for k in ("words", "seal", "wrong_password_refused", "files", "miner", "miner_runs"))
    with open(report, "w") as f:
        json.dump(out, f, indent=1)
    return 0 if out["ok"] else 1


if "--selftest" in sys.argv:
    _report = sys.argv[sys.argv.index("--selftest") + 1]
    try:
        sys.exit(selftest(_report))
    except Exception as _e:              # a windowed program must not wait on an error dialog nobody sees
        import json
        import traceback
        with open(_report, "w") as _f:
            json.dump({"ok": False, "error": "%s: %s" % (type(_e).__name__, _e), "trace": traceback.format_exc()}, _f, indent=1)
        sys.exit(2)

from polarka_windows.app import main  # noqa: E402

main()
