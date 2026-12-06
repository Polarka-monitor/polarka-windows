# Third-party software in Polarka for Windows

## IronMiner (truenorth-ironminer) 1.0.23

- Author: Ironfist (ironfist-2000), a fork of cpuminer-opt by JayDDee and earlier cpuminer authors.
- Licence: GNU General Public License, version 2 (see `ironminer\COPYING` beside Polarka.exe). `cpuminer.exe` is
  built from that source together with the libraries it names (RandomX among them); their licences come with it.
- Project: https://gitlab.com/ironfist-2000/truenorth-ironminer
- What is shipped: `ironminer/cpuminer.exe` from the project's release `ironminer-v1.0.23`
  (`truenorth-ironminer-windows-x86_64.zip`, SHA-256
  `3caf867608e20bea08442ac7a858014a2c3e9cf0ca24d32ef97cad41efcc9f1d`), unchanged.
- Its source: the tag `ironminer-v1.0.23` (commit `78f3afd4e015ba5d24cbb9c992dc2c6473706b27`). The same source
  is in this repository, `third_party/ironminer-1.0.23/truenorth-ironminer-ironminer-v1.0.23.tar.gz`
  (SHA-256 `906abda2241186d72a276d376341d6c6e024b297412967e88df64e46fdfbc14c`), and is attached to every
  release of Polarka for Windows next to the program.
- Polarka for Windows starts IronMiner as a separate program and reads its output and its local API. It does not
  link to it or change it.

## Polarka Agent wallet core

`vendor/polarka_agent` (keys, transactions, the wallet server client and the wallet) is from Polarka Agent,
https://github.com/Polarka-monitor/polarka-agent, MIT licence, by the same authors as this program.

## Python and Tk

The Windows program carries the Python runtime and Tcl/Tk, as PyInstaller packs them, under their own
licences (Python Software Foundation License; Tcl/Tk BSD-style licence).
