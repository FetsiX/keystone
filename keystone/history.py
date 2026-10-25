"""Loads the encrypted password-history database.

The file on disk (data/password_history.enc.csv) has the same columns as the
course dataset, except Previous_Password holds a Fernet token instead of the
readable password. Only the password column is encrypted: department, status
and dates are not secrets, and the app needs them in plain form (for example,
to tell whether an account is locked).

Decrypted passwords never leave this module as a list. Callers pass in a
function and get back only that function's answer, so plaintext exists in
memory just for the length of one check and is never logged or returned to
the UI.
"""

import csv
import threading
from datetime import date
from pathlib import Path

from keystone import crypto_store

ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "data" / "password_history.enc.csv"
FIELDS = [
    "Record_ID", "Username", "Department", "Previous_Password", "Date_Used",
    "Date_Changed", "Account_Status", "Change_Reason", "Failed_Attempts",
    "Compromised",
]

_lock = threading.Lock()


class HistoryStore:
    def __init__(self, path=DB_FILE):
        self.path = Path(path)
        if not self.path.exists():
            raise FileNotFoundError(
                f"{self.path.name} not found. Run setup_data.py (or start.bat) "
                "to import the password-history dataset."
            )
        with self.path.open(newline="", encoding="utf-8") as f:
            self.rows = list(csv.DictReader(f))

    # ---- account info (no secrets) ----
    def account_status(self, username):
        """Status from the user's most recent record, or None if unknown."""
        mine = self._rows_for(username)
        if not mine:
            return None
        latest = max(mine, key=lambda r: (r["Date_Changed"], int(r["Record_ID"])))
        return latest["Account_Status"]

    def department(self, username):
        mine = self._rows_for(username)
        return mine[0]["Department"] if mine else None

    def departments(self):
        return sorted({r["Department"] for r in self.rows})

    # ---- checks that need decrypted values ----
    def check_own_history(self, username, test):
        """Run test(old_password) against each of the user's previous passwords.

        Returns the first non-None result, or None. The decrypted value is a
        local variable only; it is never stored, logged or returned.
        """
        for row in self._rows_for(username):
            result = test(crypto_store.decrypt(row["Previous_Password"]))
            if result:
                return result
        return None

    def check_other_users(self, username, test):
        """Same idea for everyone else's history (used to spot passwords that
        are already in circulation). Results never say whose it was."""
        u = username.lower()
        for row in self.rows:
            if row["Username"].lower() != u:
                result = test(crypto_store.decrypt(row["Previous_Password"]))
                if result:
                    return result
        return None

    def check_compromised(self, test):
        for row in self.rows:
            if row["Compromised"].strip().lower() == "yes":
                result = test(crypto_store.decrypt(row["Previous_Password"]))
                if result:
                    return result
        return None

    # ---- write ----
    def add_password(self, username, new_password):
        """Store an accepted password (encrypted) so it counts as history."""
        with _lock:
            mine = self._rows_for(username)
            today = date.today().isoformat()
            next_id = max(int(r["Record_ID"]) for r in self.rows) + 1
            self.rows.append({
                "Record_ID": str(next_id),
                "Username": mine[0]["Username"],
                "Department": mine[0]["Department"],
                "Previous_Password": crypto_store.encrypt(new_password),
                "Date_Used": today,
                "Date_Changed": today,
                "Account_Status": "Active",
                "Change_Reason": "User Requested",
                "Failed_Attempts": "0",
                "Compromised": "No",
            })
            tmp = self.path.with_suffix(".tmp")
            with tmp.open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=FIELDS)
                w.writeheader()
                w.writerows(self.rows)
            tmp.replace(self.path)

    def _rows_for(self, username):
        u = username.lower()
        return [r for r in self.rows if r["Username"].lower() == u]
