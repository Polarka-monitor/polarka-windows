"""Sealing the recovery words in wallet.json: Windows DPAPI with a key made from the wallet's password.

The words are handed to CryptProtectData of the user's Windows account, with 32 bytes made from the password by
scrypt as its "optional entropy". To open them again it takes both: the same Windows account (DPAPI) and the
password (the entropy). A wrong password makes CryptUnprotectData fail; nothing is guessed at.

The sealed value in wallet.json:
    {"scheme": "dpapi-scrypt-1", "salt": hex, "n": 32768, "r": 8, "p": 1, "blob": base64}

Outside Windows there is no DPAPI. For development only (POLARKA_WINDOWS_DEV=1) the same value is made with a
stand-in that uses the password alone ("dev-scrypt-1"): SHAKE-256 over the scrypt key as a key stream and an
HMAC-SHA256 tag. A release built for Windows refuses that scheme.
"""

import base64
import ctypes
import hashlib
import hmac
import os
import sys
import unicodedata

from polarka_agent.wallet import Refused

SCHEME = "dpapi-scrypt-1"
DEV_SCHEME = "dev-scrypt-1"
N, R, P = 2 ** 15, 8, 1
MIN_PASSWORD = 10


def _check_length(password):
    if not isinstance(password, str) or len(password) < MIN_PASSWORD:
        raise Refused("PASSWORD", "the password has at least %d characters" % MIN_PASSWORD)


def _key(password, salt, n=N, r=R, p=P):
    if not isinstance(password, str):
        raise Refused("PASSWORD", "no password")
    # Czech letters can come typed in two forms (composed or with a combining mark); both make the same key
    password = unicodedata.normalize("NFC", password)
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, maxmem=128 * 1024 * 1024, dklen=32)


def dev_allowed():
    return sys.platform != "win32" and os.environ.get("POLARKA_WINDOWS_DEV") == "1"


# ---------------------------------------------------------------------------------------------------- DPAPI

if sys.platform == "win32":
    from ctypes import wintypes

    class _Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    _crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _crypt32.CryptProtectData.argtypes = [ctypes.POINTER(_Blob), wintypes.LPCWSTR, ctypes.POINTER(_Blob),
                                          ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_Blob)]
    _crypt32.CryptProtectData.restype = wintypes.BOOL
    _crypt32.CryptUnprotectData.argtypes = [ctypes.POINTER(_Blob), ctypes.c_void_p, ctypes.POINTER(_Blob),
                                            ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_Blob)]
    _crypt32.CryptUnprotectData.restype = wintypes.BOOL
    _kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    _kernel32.LocalFree.restype = ctypes.c_void_p
    _UI_FORBIDDEN = 0x1          # CRYPTPROTECT_UI_FORBIDDEN

    def _blob(data):
        buf = ctypes.create_string_buffer(data, len(data))
        return _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf

    def _take(out):
        try:
            return ctypes.string_at(out.pbData, out.cbData)
        finally:
            ctypes.memset(out.pbData, 0, out.cbData)        # the words do not stay behind in freed memory
            _kernel32.LocalFree(ctypes.cast(out.pbData, ctypes.c_void_p))

    def _protect(data, entropy):
        din, keep1 = _blob(data)
        ent, keep2 = _blob(entropy)
        out = _Blob()
        if not _crypt32.CryptProtectData(ctypes.byref(din), "Polarka wallet", ctypes.byref(ent), None, None,
                                         _UI_FORBIDDEN, ctypes.byref(out)):
            raise Refused("SEAL", "Windows could not seal the words (error %d)" % ctypes.get_last_error())
        return _take(out)

    def _unprotect(data, entropy):
        din, keep1 = _blob(data)
        ent, keep2 = _blob(entropy)
        out = _Blob()
        if not _crypt32.CryptUnprotectData(ctypes.byref(din), None, ctypes.byref(ent), None, None,
                                           _UI_FORBIDDEN, ctypes.byref(out)):
            raise Refused("PASSWORD", "wrong password, or this wallet was sealed under another Windows account")
        return _take(out)


# ---------------------------------------------------------------------------------------------------- stand-in

def _stream(key, nonce, length):
    return hashlib.shake_256(b"polarka-dev-seal" + key + nonce).digest(length)


def _dev_seal(data, key):
    nonce = os.urandom(16)
    body = bytes(a ^ b for a, b in zip(data, _stream(key, nonce, len(data))))
    tag = hmac.new(key, nonce + body, hashlib.sha256).digest()
    return nonce + tag + body


def _dev_open(blob, key):
    nonce, tag, body = blob[:16], blob[16:48], blob[48:]
    if not hmac.compare_digest(tag, hmac.new(key, nonce + body, hashlib.sha256).digest()):
        raise Refused("PASSWORD", "wrong password")
    return bytes(a ^ b for a, b in zip(body, _stream(key, nonce, len(body))))


# ---------------------------------------------------------------------------------------------------- the two calls

def sealer(password):
    """A seal function for Wallet.create: words -> the value kept in wallet.json."""
    _check_length(password)             # a new password is long enough; opening takes whatever was set then

    def seal(words):
        salt = os.urandom(16)
        key = _key(password, salt)
        data = words.encode("utf-8")
        if sys.platform == "win32":
            scheme, blob = SCHEME, _protect(data, key)
        elif dev_allowed():
            scheme, blob = DEV_SCHEME, _dev_seal(data, key)
        else:
            raise Refused("SEAL", "words are sealed on Windows only")
        return {"scheme": scheme, "salt": salt.hex(), "n": N, "r": R, "p": P, "blob": base64.b64encode(blob).decode("ascii")}
    return seal


def unsealer(password):
    """An unseal function for Wallet(unseal=): the value kept in wallet.json -> the words."""
    def unseal(value):
        try:
            scheme, salt = value["scheme"], bytes.fromhex(value["salt"])
            n, r, p = int(value["n"]), int(value["r"]), int(value["p"])
            blob = base64.b64decode(value["blob"], validate=True)
        except (KeyError, TypeError, ValueError):
            raise Refused("SEALED", "the sealed words in wallet.json cannot be read")
        if (n, r, p) != (N, R, P) or len(salt) != 16:
            # only the settings this program seals with: a changed file must not make the key weaker or the work endless
            raise Refused("SEALED", "the sealed words in wallet.json name settings this program does not use")
        key = _key(password, salt, n, r, p)
        if scheme == SCHEME and sys.platform == "win32":
            data = _unprotect(blob, key)
        elif scheme == DEV_SCHEME and dev_allowed():
            data = _dev_open(blob, key)
        else:
            raise Refused("SEALED", "the words were sealed in a way this program does not open here (%s)" % scheme)
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError:
            raise Refused("SEALED", "the sealed words in wallet.json are damaged")
    return unseal
