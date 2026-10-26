"""Puts every check together and turns results into plain-language feedback.

Three modes:
  live   - as the user types: basic rules only (fast, no database)
  deep   - after the user pauses: adds history and breach checks, saves nothing
  submit - the Change password button: everything, plus the confirm field;
           an accepted password is stored (encrypted) as the new current one

What the UI gets back is only labels, pass/fail states and sentences. It never
gets an old password, a date, or whose password something was.
"""

import secrets
from pathlib import Path

from keystone import rules, similarity
from keystone.crypto_store import DecryptError

ROOT = Path(__file__).resolve().parent.parent

CHECKS = [
    ("length", "12 to 64 characters"),
    ("variety", "At least 3 of these 4: capital letter, lowercase letter, number, symbol (not needed at 16+ characters)"),
    ("username", "Doesn't include your username or name"),
    ("predictable", "Not a common word or easy pattern"),
    ("history", "Not one of your old passwords, or too close to one"),
    ("breached", "Not a known breached or widely used password"),
]

# Most serious first: a breached or reused password has to be replaced
# entirely, so fixing its length first would be wasted effort.
ORDER = ["account", "username_empty", "password_empty", "breached", "history",
         "predictable", "username", "spaces", "length", "variety", "confirm"]

SIMILAR_TEXT = {
    "exact": "You've used this password before. Pick one you haven't used.",
    "case_only": "This is one of your old passwords with different capital letters. Pick something new.",
    "ending_only": "This is too close to one of your old passwords: only the numbers or symbols changed. Change the main word, or try a passphrase.",
    "lookalike": "This is too close to one of your old passwords. Swapping letters for look-alikes (like @ for a, or 0 for o) doesn't make it different enough.",
    "built_on": "This is built on one of your old passwords with something added. Start from a new word, or try a passphrase.",
    "few_edits": "This is only a few characters different from one of your old passwords. Make a bigger change, or try a passphrase.",
}

ACCOUNT_TEXT = ("We couldn't start a password change for that username. Check the "
                "spelling. If it's right, your account may be locked: contact the "
                "IT Help Desk.")

WORDS = (ROOT / "data" / "passphrase_words.txt").read_text(encoding="utf-8").split()


def _problem(pid, field, message, fix=None, action=None):
    return {"id": pid, "field": field, "message": message, "fix": fix, "action": action}


def evaluate(store, username, password, confirm="", mode="live"):
    username = (username or "").strip()
    password = password or ""
    confirm = confirm or ""
    deep = mode in ("deep", "submit")
    submit = mode == "submit"

    states, details, problems = {}, {}, []

    # ---- account ----
    status = store.account_status(username) if username else None
    account_ok = status is not None and status.lower() == "active"
    if submit and not username:
        problems.append(_problem("username_empty", "username", "Enter your username.",
                                 "Type the username you sign in with, like jsmith."))
    elif submit and not account_ok:
        problems.append(_problem("account", "username", ACCOUNT_TEXT))

    if not password:
        for cid, _ in CHECKS:
            states[cid], details[cid] = "idle", ""
        if submit:
            problems.append(_problem("password_empty", "password", "Enter a new password.",
                                     "Type a new password, or press Suggest a passphrase."))
        return _package(states, details, problems, mode, password)

    # ---- basic rules (every mode) ----
    ok, d = rules.length_check(password)
    states["length"], details["length"] = _st(ok), d
    if not ok:
        if len(password) > rules.MAX_LEN:
            problems.append(_problem("length", "password", f"It's {len(password)} characters. The limit is {rules.MAX_LEN}.",
                                     "Shorten it. Nothing was cut off without telling you."))
        else:
            need = rules.MIN_LEN - len(password)
            problems.append(_problem("length", "password", f"Add {need} more character{'s' if need != 1 else ''} (12 minimum).",
                                     "Adding a word is the easiest way."))

    ok, d = rules.variety_check(password)
    states["variety"], details["variety"] = _st(ok), d
    if not ok:
        add = rules.missing_types_text(password)
        problems.append(_problem("variety", "password",
                                 f"Add {add}. Or keep going to {rules.PASSPHRASE_LEN}+ characters and this rule doesn't apply.",
                                 None))

    ok, d = rules.username_check(password, username)
    states["username"] = "pending" if ok is None else _st(ok)
    details["username"] = "" if ok else d
    if ok is False:
        problems.append(_problem("username", "password", "It contains your username or name, which is the first thing someone would guess.",
                                 "Take your name out."))

    ok, code = rules.predictable_check(password)
    states["predictable"] = _st(ok)
    details["predictable"] = "" if ok else "Easy to guess"
    if not ok:
        problems.append(_problem("predictable", "password", rules.PREDICTABLE_TEXT[code],
                                 "Try 3 or 4 unrelated words together, like a short odd sentence."))

    if password != password.strip():
        problems.append(_problem("spaces", "password",
                                 "It starts or ends with a space. That's usually a copy-paste accident.",
                                 None, "trim"))

    # ---- history + breach (deep and submit) ----
    if deep and account_ok:
        try:
            reason = store.check_own_history(username, lambda old: similarity.compare(password, old))
            states["history"] = _st(reason is None)
            details["history"] = "" if reason is None else "Too close to an old one"
            if reason:
                problems.append(_problem("history", "password", SIMILAR_TEXT[reason], None))

            breached = _breach_reason(store, username, password)
            states["breached"] = _st(breached is None)
            details["breached"] = "" if breached is None else "Known to attackers"
            if breached:
                problems.append(_problem("breached", "password", breached,
                                         "Pick something completely different. Changing a number won't be enough."))
        except DecryptError:
            problems.append(_problem("account", "username",
                                     "We can't check your password history right now. Contact the IT Help Desk."))
            states["history"] = states["breached"] = "pending"
    else:
        states["history"] = states["breached"] = "pending"
        if not username:
            wait = "Needs your username"
        elif account_ok:
            wait = "Checked when you pause typing"
        else:
            wait = "Checked when you press Change password"
        details["history"] = details["breached"] = wait

    # ---- confirm (submit only) ----
    if submit and password and confirm != password:
        problems.append(_problem("confirm", "confirm",
                                 "Type the same password again in Confirm." if confirm else "Re-type your new password in Confirm.",
                                 None))

    result = _package(states, details, problems, mode, password, confirm)
    result["types"] = rules.char_types(password)
    result["passphrase"] = len(password) >= rules.PASSPHRASE_LEN
    if submit and result["status"] == "accepted":
        store.add_password(username, password)
    return result


def _breach_reason(store, username, password):
    low = password.lower()
    if low in rules.COMMON:
        return "This password is on a list of passwords that attackers already have."

    def vs_breached(old):
        return similarity.compare(password, old) in ("exact", "case_only", "ending_only", "few_edits")
    if store.check_compromised(vs_breached):
        return "This password, or one almost exactly like it, has shown up in a breach. Attackers try those first."

    # Someone else in the organization already used it. Never say who.
    if store.check_other_users(username, lambda old: password.lower() == old.lower()):
        return "This password is too widely used to be safe."
    return None


def _st(ok):
    return "pass" if ok else "fail"


def _package(states, details, problems, mode, password, confirm=""):
    problems.sort(key=lambda p: ORDER.index(p["id"]))
    checks = [{"id": cid, "label": label, "state": states.get(cid, "idle"),
               "detail": details.get(cid, "")} for cid, label in CHECKS]
    done = sum(c["state"] == "pass" for c in checks)
    blocking = problems or any(c["state"] == "fail" for c in checks)

    if mode == "submit":
        status = "rejected" if blocking or any(c["state"] != "pass" for c in checks) else "accepted"
    else:
        status = "in_progress"

    if not password:
        next_step = "Type a new password. The list below shows what it needs."
    elif problems:
        top = problems[0]
        next_step = top["fix"] or top["message"]
    elif done < len(checks):
        next_step = "Looks good so far. Pause for a second to run the last checks, or press Change password."
    else:
        next_step = ("All checks pass. Press Change password." if confirm == password
                     else "All checks pass. Re-type it in Confirm, then press Change password.")

    return {"status": status, "checks": checks, "done": done, "total": len(checks),
            "problems": problems, "next_step": next_step}


def suggest_passphrase(store, username):
    """Four random words from the EFF short wordlist, joined by hyphens.

    `secrets` (not `random`) so the choice is cryptographically unpredictable.
    Retries until the suggestion itself passes every check.
    """
    for _ in range(20):
        phrase = "-".join(secrets.choice(WORDS) for _ in range(4))
        if len(phrase) < rules.PASSPHRASE_LEN or len(phrase) > rules.MAX_LEN:
            continue
        r = evaluate(store, username, phrase, phrase, mode="deep")
        if not r["problems"] and all(c["state"] in ("pass", "pending") for c in r["checks"]):
            return phrase
    return phrase
