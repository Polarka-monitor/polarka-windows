#!/bin/sh
# Copies the wallet core of polarka-agent (keys, tx, server, wallet) into vendor/. Usage: tools/vendor_agent.sh PATH_TO_POLARKA_AGENT
set -eu
SRC=$1
cp "$SRC"/polarka_agent/keys.py "$SRC"/polarka_agent/tx.py "$SRC"/polarka_agent/server.py "$SRC"/polarka_agent/wallet.py "$SRC"/polarka_agent/english.txt vendor/polarka_agent/
cp "$SRC"/LICENSE vendor/polarka_agent/LICENSE
printf '"""Polarka Agent wallet core, vendored from polarka-agent %s. Do not edit here: tools/vendor_agent.sh."""\n__version__ = "0.2.10+windows"\n' "$(git -C "$SRC" rev-parse --short HEAD)" > vendor/polarka_agent/__init__.py
