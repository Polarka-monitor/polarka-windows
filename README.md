# Polarka for Windows

A TrueNorth (NORTH) wallet and miner for people, in one program for Windows 10 and 11.

- **Wallet**: a new wallet (24 recovery words, checked back) or one restored from its words. Balance, history,
  receiving addresses, and payments shown in full and confirmed with the password before anything leaves.
- **Mining**: one button mines in the Polarka pool with IronMiner, to the wallet's own address. Nothing to
  download: the block chain stays on the servers. The pool pays for every share, every ten minutes from 1 NORTH.
- **Keys**: the recovery words are sealed in `%APPDATA%\Polarka\wallet\wallet.json` with Windows DPAPI and a key
  made from the wallet's password (scrypt). Opening them takes both the same Windows account and the password, so
  a copy of the folder does not move the wallet to another computer or a reinstalled Windows. The words on paper
  are the only backup; "I forgot the password" on the opening screen sets the old file aside (never deletes it)
  and restores the wallet from them.

Czech and English.

## Install

Download `Polarka-Setup-<version>.exe` from the releases, check its SHA-256 against `SHA256SUMS`, and run it. It
installs for the current user, without administrator rights. A portable zip is there too.

The program is not signed with a certificate. Windows SmartScreen shows "Windows protected your PC" the first
time: "More info", then "Run anyway". Antivirus programs often flag miners as unwanted; if mining does not start,
allow that one blocked item in Windows Security (Protection history), or exclude only the file
`ironminer\cpuminer.exe` in the program's folder. Do not exclude the whole folder.

The miner runs only while the program runs: it is in a Windows job object that ends it with the program, however
the program ends.

Optional, for 10 to 20 % more hash rate (Windows Pro and above): give your account the "Lock pages in memory" right
(secpol.msc, Local Policies, User Rights Assignment), then sign out and in again.

## What it talks to

- `https://api.northboundwallet.org`, the public server of the Northbound project, for balances, history and
  sending payments. It never sees the keys or the words, but it does see the wallet's addresses, balance and
  payments. It is not run by this project.
- `pool.polarka.org:3333` (stratum, through IronMiner) and `https://pool.polarka.org/v1/account` for the pool.

## Build

The build runs on GitHub Actions (`.github/workflows/build.yml`): tests, IronMiner from `third_party/` checked
against its SHA-256, PyInstaller, a self-test of the built program (`Polarka.exe --selftest report.json`), Inno
Setup, and `SHA256SUMS`. Actions are pinned by commit, PyInstaller and its dependencies by hash
(`build/requirements-build.txt`).

Errors the window cannot show are written to `%APPDATA%\Polarka\polarka-errors.log`.

For development on another system: `POLARKA_WINDOWS_DEV=1 POLARKA_MINER=/path/to/cpuminer python3 -m polarka_windows`
(the words are then sealed with a stand-in that uses the password alone; a Windows build refuses it).

## Licences

MIT for this program (`LICENSE`). IronMiner is GPL v2, shipped unchanged with its source; see `THIRD_PARTY.md`.
