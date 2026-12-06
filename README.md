# Polarka for Windows

A TrueNorth (NORTH) wallet and miner for people, in one program for Windows 10 and 11.

- **Wallet**: a new wallet (24 recovery words, checked back) or one restored from its words. Balance, history,
  receiving addresses, and payments shown in full and confirmed with the password before anything leaves.
- **Mining**: one button mines in the Polarka pool with IronMiner, to the wallet's own address. Nothing to
  download: the block chain stays on the servers. The pool pays for every share, every ten minutes from 1 NORTH.
- **Keys**: the recovery words are sealed in `%APPDATA%\Polarka\wallet\wallet.json` with Windows DPAPI and a key
  made from the wallet's password (scrypt). Opening them takes both the same Windows account and the password.
  The words on paper are the only backup.

Czech and English.

## Install

Download `Polarka-Setup-<version>.exe` from the releases, check its SHA-256 against `SHA256SUMS`, and run it. It
installs for the current user, without administrator rights. A portable zip is there too.

The program is not signed with a certificate. Windows SmartScreen shows "Windows protected your PC" the first
time: "More info", then "Run anyway". Antivirus programs often flag miners as unwanted; if mining does not start,
add the program's folder to the exclusions.

Optional, for 10 to 20 % more hash rate: give your account the "Lock pages in memory" right (secpol.msc, Local
Policies, User Rights Assignment), then sign out and in again.

## What it talks to

- `https://api.northboundwallet.org`, the public server of the Northbound project, for balances, history and
  sending payments. It never sees the keys. It is not run by this project.
- `pool.polarka.org:3333` (stratum, through IronMiner) and `https://pool.polarka.org/v1/account` for the pool.

## Build

The build runs on GitHub Actions (`.github/workflows/build.yml`): tests, IronMiner from `third_party/` checked
against its SHA-256, PyInstaller, a self-test of the built program (`Polarka.exe --selftest report.json`), Inno
Setup, and `SHA256SUMS`.

For development on another system: `POLARKA_WINDOWS_DEV=1 POLARKA_MINER=/path/to/cpuminer python3 -m polarka_windows`
(the words are then sealed with a stand-in that uses the password alone; a Windows build refuses it).

## Licences

MIT for this program (`LICENSE`). IronMiner is GPL v2, shipped unchanged with its source; see `THIRD_PARTY.md`.
