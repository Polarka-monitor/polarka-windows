"""What the Polarka pool says about one address: shares, earned, paid, owed. Read only, no account, no key."""

import json
import urllib.parse
import urllib.request

POOL = "https://pool.polarka.org"


def account(address, pool=POOL, timeout=15):
    url = "%s/v1/account?%s" % (pool, urllib.parse.urlencode({"address": address}))
    req = urllib.request.Request(url, headers={"User-Agent": "polarka-windows"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read(65536).decode("utf-8"))
    if not isinstance(data, dict) or data.get("address") != address:
        raise ValueError("the pool answered about another address")
    out = {"shares": int(data.get("shares", 0))}
    for k in ("earned", "paid", "on_the_way", "owed", "pays_from"):
        v = data.get(k)
        out[k] = v if isinstance(v, str) else "0"
    return out
