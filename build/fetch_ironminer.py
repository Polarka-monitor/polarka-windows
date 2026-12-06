"""Puts IronMiner into build/ironminer from third_party/, after checking the SHA-256 of what is there."""

import hashlib
import io
import os
import shutil
import sys
import tarfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "third_party", "ironminer-1.0.23")
OUT = os.path.join(ROOT, "build", "ironminer")
ZIP = "truenorth-ironminer-windows-x86_64.zip"
TAR = "truenorth-ironminer-ironminer-v1.0.23.tar.gz"


def sums():
    out = {}
    with open(os.path.join(SRC, "SHA256SUMS")) as f:
        for line in f:
            h, name = line.split()
            out[name] = h
    return out


def checked(name, want):
    with open(os.path.join(SRC, name), "rb") as f:
        data = f.read()
    got = hashlib.sha256(data).hexdigest()
    if got != want[name]:
        sys.exit("%s: SHA-256 %s, expected %s" % (name, got, want[name]))
    return data


def main():
    want = sums()
    z = checked(ZIP, want)
    t = checked(TAR, want)
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    with zipfile.ZipFile(io.BytesIO(z)) as zf:
        for member in ("truenorth-ironminer-windows-x86_64/cpuminer.exe", "truenorth-ironminer-windows-x86_64/README.md"):
            with open(os.path.join(OUT, os.path.basename(member)), "wb") as f:
                f.write(zf.read(member))
    with tarfile.open(fileobj=io.BytesIO(t), mode="r:gz") as tf:
        for name in ("COPYING", "LICENSE"):
            member = tf.extractfile("truenorth-ironminer-ironminer-v1.0.23/" + name)
            with open(os.path.join(OUT, name), "wb") as f:
                f.write(member.read())
    with open(os.path.join(OUT, "SOURCE.txt"), "w") as f:
        f.write("IronMiner 1.0.23 is free software under the GNU GPL v2 (COPYING).\n"
                "Its source code: https://gitlab.com/ironfist-2000/truenorth-ironminer/-/tree/ironminer-v1.0.23\n"
                "and the file %s (SHA-256 %s), attached to the release of Polarka for Windows\n"
                "and kept in https://github.com/Polarka-monitor/polarka-windows (third_party/).\n"
                "cpuminer.exe is built from that source together with the libraries it names (RandomX among them);\n"
                "their licences come with that source.\n" % (TAR, want[TAR]))
    print("IronMiner ready in", OUT, sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
