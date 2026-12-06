import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "vendor"))
sys.path.insert(0, HERE)

from polarka_agent import keys  # noqa: E402
from polarka_agent.wallet import Refused, Wallet  # noqa: E402
from polarka_windows import miner, money, seal, texts  # noqa: E402

URL = "http://127.0.0.1:9"


class SealTest(unittest.TestCase):
    def setUp(self):
        if sys.platform != "win32":
            p = mock.patch.dict(os.environ, {"POLARKA_WINDOWS_DEV": "1"})
            p.start()
            self.addCleanup(p.stop)

    def folder(self):
        return os.path.join(tempfile.mkdtemp(), "wallet")

    def test_round_trip_and_wrong_password(self):
        f = self.folder()
        words = Wallet.create(f, "main", URL, seal=seal.sealer("correct horse"))
        w = Wallet(f, unseal=seal.unsealer("correct horse"))
        self.assertEqual(w.account.address(0, 0), keys.Account.from_words(words, "main").address(0, 0))
        with open(os.path.join(f, "wallet.json")) as fh:
            text = fh.read()
        self.assertNotIn(words.split()[0] + " " + words.split()[1], text)
        with self.assertRaises(Refused) as e:
            Wallet(f, unseal=seal.unsealer("wrong horse"))
        self.assertEqual(e.exception.kind, "PASSWORD")

    def test_both_forms_of_a_czech_letter_make_the_same_key(self):
        composed, combining = "heslo\u017elut\u00fd", "heslo\u007a\u030clut\u0079\u0301"
        self.assertNotEqual(composed, combining)
        value = seal.sealer(composed)("abandon ability")
        self.assertEqual(seal.unsealer(combining)(value), "abandon ability")

    def test_an_older_shorter_password_still_opens(self):
        value = seal.sealer("correct horse")("abandon ability")
        with mock.patch.object(seal, "MIN_PASSWORD", 20):
            self.assertEqual(seal.unsealer("correct horse")(value), "abandon ability")

    def test_short_password_is_refused_before_anything_is_made(self):
        with self.assertRaises(Refused) as e:
            seal.sealer("nine char")
        self.assertEqual(e.exception.kind, "PASSWORD")

    def test_each_seal_differs(self):
        s = seal.sealer("correct horse")
        a, b = s("abandon ability"), s("abandon ability")
        self.assertNotEqual(a["salt"], b["salt"])
        self.assertNotEqual(a["blob"], b["blob"])

    def test_damaged_value_is_refused(self):
        s = seal.sealer("correct horse")("abandon ability")
        for bad in ({}, dict(s, n=3), dict(s, n=2 ** 14), dict(s, n=2 ** 20, r=16), dict(s, salt="00"), dict(s, blob="!!"),
                    dict(s, scheme="other")):
            with self.assertRaises(Refused):
                seal.unsealer("correct horse")(bad)

    @unittest.skipIf(sys.platform == "win32", "the stand-in exists outside Windows only")
    def test_stand_in_needs_the_development_switch(self):
        value = seal.sealer("correct horse")("abandon ability")
        with mock.patch.dict(os.environ, {"POLARKA_WINDOWS_DEV": "0"}):
            with self.assertRaises(Refused):
                seal.unsealer("correct horse")(value)
            with self.assertRaises(Refused):
                seal.sealer("correct horse")("abandon ability")


class WalletFilesTest(unittest.TestCase):
    """The vendored wallet's files on this system (on Windows CI: msvcrt locks and binary writes)."""

    def test_lock_and_journal(self):
        f = os.path.join(tempfile.mkdtemp(), "wallet")
        Wallet.create(f, "main", URL)
        w = Wallet(f)
        for _ in range(3):
            with w:
                self.assertIsNotNone(w._lock)
        w._note({"event": "signed", "txid": "aa", "t": 1})
        w._note({"event": "signed", "txid": "bb", "t": 2})
        with open(os.path.join(f, "journal.jsonl"), "rb") as fh:
            raw = fh.read()
        self.assertNotIn(b"\r", raw)
        self.assertEqual(sorted(w._journal()), ["aa", "bb"])
        w._save_state({"handed": 3})
        self.assertEqual(w._state(), {"handed": 3})


class MoneyTest(unittest.TestCase):
    def test_amounts(self):
        for text, value in (("12", 12 * 10 ** 8), ("0.5", 5 * 10 ** 7), ("0,5", 5 * 10 ** 7), (" 2,25 ", 225 * 10 ** 6),
                            ("0,125", 125 * 10 ** 5), ("0.125", 125 * 10 ** 5), ("1.00000001", 10 ** 8 + 1), ("1.5", 15 * 10 ** 7)):
            self.assertEqual(money.parse_amount(text), value, text)
        for text in ("", "0", "0,0", "1,000", "12,500", "1.000", "2.500", "1 000", "1.000,5", "1,2,3", "-1", "1e3", "0.000000001", "abc"):
            with self.assertRaises(Refused, msg=text):
                money.parse_amount(text)


class MinerTest(unittest.TestCase):
    def test_summary(self):
        s = miner.parse_summary("NAME=cpuminer-opt;VER=26.1;API=1.0;ALGO=randomx;CPUS=2;URL=pool.polarka.org:3333;HS=1367.08;"
                                "KHS=1.37;ACC=4;REJ=0;SOL=0;ACCMN=3.200;DIFF=0.007123;TEMP=0.0;FAN=0;FREQ=0;UPTIME=75;TS=1796560588|")
        self.assertEqual(s, {"hashrate": 1367.08, "accepted": 4, "rejected": 0, "uptime": 75})
        self.assertEqual(miner.parse_summary(""), {})

    def test_command(self):
        c = miner.command("north1zabc", 4, path="cpuminer.exe")
        self.assertEqual(c[:3], ["cpuminer.exe", "-a", "randomx"])
        self.assertIn("stratum+tcp://pool.polarka.org:3333", c)
        self.assertEqual(c[c.index("-u") + 1], "north1zabc")
        self.assertEqual(c[c.index("-t") + 1], "4")
        self.assertEqual(c[c.index("-b") + 1], "127.0.0.1:4048")
        for bad in (("north1zabc", 0), ("north1 zabc", 2), ("", 2)):
            with self.assertRaises(ValueError):
                miner.command(*bad, path="x")

    def test_notices(self):
        self.assertEqual(miner.notice_of("Large pages not available, enable Lock pages in memory"), "LARGE_PAGES")
        self.assertEqual(miner.notice_of("API bind to port 4048 failed"), "PORT_BUSY")
        self.assertEqual(miner.notice_of("[..] Stratum connection failed: Connection refused"), "NO_POOL")
        self.assertIsNone(miner.notice_of("[..] 4 Accepted 4 S0 R0 B0"))

    @unittest.skipIf(sys.platform == "win32", "uses a shell script as a stand-in miner")
    def test_start_read_stop(self):
        d = tempfile.mkdtemp()
        fake = os.path.join(d, "cpuminer")
        with open(fake, "w") as f:
            f.write("#!/bin/sh\necho 'Large pages not available'\necho \"args $*\"\nexec sleep 30\n")
        os.chmod(fake, 0o755)
        m = miner.Miner(path=fake, api_port=1)
        m.start("north1zabc", 2)
        self.assertTrue(m.running())
        for _ in range(50):
            if len(m.recent()) >= 2:
                break
            import time
            time.sleep(0.05)
        self.assertIn("LARGE_PAGES", m.notices)
        self.assertTrue(any("-u north1zabc" in line for line in m.recent()))
        self.assertEqual(m.summary(timeout=0.2), {})
        self.assertIsNone(m.ended_by_itself())
        m.stop()
        self.assertFalse(m.running())
        self.assertIsNone(m.ended_by_itself())

    @unittest.skipIf(sys.platform == "win32", "uses a shell script as a stand-in miner")
    def test_a_miner_that_ends_by_itself_is_noticed(self):
        d = tempfile.mkdtemp()
        fake = os.path.join(d, "cpuminer")
        with open(fake, "w") as f:
            f.write("#!/bin/sh\necho 'bye'\nexit 3\n")
        os.chmod(fake, 0o755)
        m = miner.Miner(path=fake, api_port=1)
        m.start("north1zabc", 1)
        import time
        for _ in range(100):
            if not m.running():
                break
            time.sleep(0.05)
        self.assertEqual(m.ended_by_itself(), 3)

    def test_development_switch_is_ignored_in_the_released_program(self):
        with mock.patch.dict(os.environ, {"POLARKA_MINER": "/tmp/evil"}):
            self.assertEqual(miner.miner_path(), "/tmp/evil")
            with mock.patch.object(sys, "frozen", True, create=True):
                self.assertNotEqual(miner.miner_path(), "/tmp/evil")


class TextsTest(unittest.TestCase):
    def test_same_keys_in_both_languages(self):
        self.assertEqual(set(texts.CS), set(texts.EN))
        self.assertEqual(set(texts.REFUSALS["cs"]), set(texts.REFUSALS["en"]))

    def test_placeholders_match(self):
        import string
        for k in texts.EN:
            names = lambda t: {f for _, f, _, _ in string.Formatter().parse(t) if f}
            self.assertEqual(names(texts.CS[k]), names(texts.EN[k]), k)


if __name__ == "__main__":
    unittest.main()
