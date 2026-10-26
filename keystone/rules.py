"""Basic password rules that don't need the history database.

Policy (see README "Password policy" for the reasoning):
  - Length: 12 to 64 characters. Spaces and any Unicode character allowed.
  - Character variety: passwords under 16 characters need 3 of 4 types
    (upper, lower, number, symbol). 16+ characters (a passphrase) skip this,
    following NIST SP 800-63B-4, which says length beats forced complexity.
  - Must not contain the username or the surname part of it.
  - Must not be a common password or a predictable pattern.

Word lists live in data/ so the policy can be tuned without touching code.
"""

import re
from pathlib import Path

from keystone.similarity import base, LEET

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

MIN_LEN = 12
MAX_LEN = 64
PASSPHRASE_LEN = 16
TYPES_NEEDED = 3
RUN_LEN = 4  # keyboard walks / sequences / repeats this long count


def _read_list(name):
    lines = (DATA / name).read_text(encoding="utf-8").splitlines()
    return [ln.strip().lower() for ln in lines if ln.strip() and not ln.startswith("#")]


COMMON = set(_read_list("common_passwords.txt"))
PREDICTABLE_WORDS = set(_read_list("predictable_words.txt"))
KEYBOARD_ROWS = _read_list("keyboard_patterns.txt")
SEASON_YEAR = re.compile(
    r"(?<![a-z])(spring|summer|fall|autumn|winter|january|february|march|april|may|june|"
    r"july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sept?|"
    r"oct|nov|dec)\W*(19|20)?\d\d", re.I)


def char_types(pw):
    return {
        "upper": any(c.isupper() for c in pw),
        "lower": any(c.islower() for c in pw),
        "number": any(c.isdigit() for c in pw),
        "symbol": any(not c.isalnum() for c in pw),
    }


def length_check(pw):
    n = len(pw)
    if n < MIN_LEN:
        return False, f"{n} of {MIN_LEN} characters"
    if n > MAX_LEN:
        return False, f"{n} characters, the limit is {MAX_LEN}"
    return True, f"{n} characters"


# Plain names for messages (usability test 10/25: "Add a upper" confused the tester).
TYPE_NAMES = {"upper": "a capital letter", "lower": "a lowercase letter",
              "number": "a number", "symbol": "a symbol (a space counts)"}


def missing_types_text(pw):
    missing = [TYPE_NAMES[t] for t, ok in char_types(pw).items() if not ok]
    return " or ".join(missing)


def variety_check(pw):
    if len(pw) >= PASSPHRASE_LEN:
        return True, "Not needed at 16+ characters"
    have = sum(char_types(pw).values())
    if have >= TYPES_NEEDED:
        return True, f"Has {have} of the 4 kinds"
    return False, f"Has {have} of the 4 kinds, needs {TYPES_NEEDED}"


def username_parts(username):
    """The username itself plus the surname part (agarcia -> garcia)."""
    u = username.strip().lower()
    parts = {u}
    if len(u) >= 5:
        parts.add(u[1:])
    return {p for p in parts if len(p) >= 4}


def username_check(pw, username):
    if not username.strip():
        return None, "Enter your username first"
    flat = pw.lower()
    leet_flat = flat.translate(LEET)
    for part in username_parts(username):
        if part in flat or part.translate(LEET) in leet_flat:
            return False, "Contains your username or name"
    return True, "Doesn't include your name"


def _has_run(s, alphabet):
    """True if s has RUN_LEN+ characters in a row from alphabet, either direction."""
    for row in (alphabet, alphabet[::-1]):
        for i in range(len(row) - RUN_LEN + 1):
            if row[i:i + RUN_LEN] in s:
                return True
    return False


def predictable_check(pw):
    """Return (ok, reason_code)."""
    low = pw.lower()
    b = base(pw)
    if low in COMMON or low.strip() in COMMON:
        return False, "common"
    if b and (b in COMMON and len(b) >= 4 or b in PREDICTABLE_WORDS):
        return False, "common_word"
    lead = re.match(r"[^a-z]*([a-z]+)", low)
    if len(pw) < PASSPHRASE_LEN and lead and lead.group(1) in PREDICTABLE_WORDS:
        return False, "common_word"
    if SEASON_YEAR.search(low):
        return False, "season_year"
    if any(_has_run(low, row) for row in KEYBOARD_ROWS):
        return False, "keyboard"
    if _has_run(low, "abcdefghijklmnopqrstuvwxyz") or _has_run(low, "0123456789"):
        return False, "sequence"
    if re.search(r"(.)\1{%d,}" % (RUN_LEN - 1), low):
        return False, "repeat"
    return True, None


PREDICTABLE_TEXT = {
    "common": "This is one of the most common passwords, so it's among the first ones attackers try.",
    "common_word": "It's built on a very common word (like \"password\", \"welcome\" or a season). Attackers try those first, with numbers and symbols added.",
    "season_year": "A season or month plus a year (like Summer2024) is one of the first patterns attackers try.",
    "keyboard": "It has a keyboard pattern (like qwerty or asdf) that's easy to guess.",
    "sequence": "It has a run like abcd or 1234 that's easy to guess.",
    "repeat": "It repeats the same character 4 or more times in a row.",
}
