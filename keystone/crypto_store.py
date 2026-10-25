"""Encryption and decryption for the stored password history.

This is the ONLY module that touches the key or calls encrypt/decrypt. The UI
(app.py, templates, static files) never imports it directly; it only receives
pass/fail results from keystone.evaluate.

Method: Fernet from the `cryptography` library (AES-128-CBC + HMAC-SHA256).
Every token carries an authentication tag, so a token that was edited by hand
fails to decrypt instead of silently returning garbage.

Where the key lives (checked in this order):
  1. The KEYSTONE_KEY environment variable (how a real deployment would pass it
     in from a secrets vault or OS keychain).
  2. keys/history.key, a separate file created by setup_data.py. It is never
     part of the source code and is listed in .gitignore.
"""

import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

ROOT = Path(__file__).resolve().parent.parent
KEY_FILE = ROOT / "keys" / "history.key"
ENV_VAR = "KEYSTONE_KEY"


class KeyMissingError(RuntimeError):
    pass


class DecryptError(RuntimeError):
    pass


def generate_key_file(path=KEY_FILE):
    """Create a new random key file. Used only by setup_data.py."""
    path.parent.mkdir(parents=True, exist_ok=True)
    key = Fernet.generate_key()
    path.write_bytes(key)
    return path


def _load_key():
    env_key = os.environ.get(ENV_VAR)
    if env_key:
        return env_key.strip().encode()
    if KEY_FILE.exists():
        return KEY_FILE.read_bytes().strip()
    raise KeyMissingError(
        "No encryption key found. Run setup_data.py (or start.bat) first, "
        f"or set the {ENV_VAR} environment variable."
    )


def _fernet():
    return Fernet(_load_key())


def encrypt(plaintext):
    """Encrypt one value and return a text token safe to store in a CSV."""
    return _fernet().encrypt(plaintext.encode("utf-8")).decode("ascii")


def decrypt(token):
    """Decrypt one stored token. Called only while a check is running."""
    try:
        return _fernet().decrypt(token.encode("ascii")).decode("utf-8")
    except InvalidToken as exc:
        raise DecryptError(
            "A stored history value could not be decrypted. The data file was "
            "edited, or it was encrypted with a different key."
        ) from exc
