"""Amounts as people type them: "12", "0.5", "0,5". Anything that could be read two ways is refused."""

import re

from polarka_agent.wallet import Refused, units

_PLAIN = re.compile(r"^[0-9]{1,12}([.,][0-9]{1,8})?$")


def parse_amount(text):
    """Base units of NORTH. A comma is a decimal comma; "1,000" or "1 000" or "1.000,5" are refused, since a
    thousands separator would make a thousand into one."""
    t = text.strip()
    if not _PLAIN.match(t):
        raise Refused("AMOUNT", "an amount is digits with at most one decimal point or comma and 8 decimals")
    head, _, tail = t.replace(",", ".").partition(".")
    if "," in t and len(tail) == 3 and head != "0":
        raise Refused("AMOUNT", "a comma followed by three digits could be a thousands separator")
    value = units(t.replace(",", "."))
    if value <= 0:
        raise Refused("AMOUNT", "nothing to send")
    return value
