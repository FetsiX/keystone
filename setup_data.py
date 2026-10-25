"""One-time setup: create the key and encrypt the password-history dataset.

    python setup_data.py                      # uses data/import/CYB3038_Password_History_Dataset.csv
    python setup_data.py path/to/history.csv  # or any CSV with the same columns
    python setup_data.py --new-key ...        # replace the key and re-encrypt

Reads the plaintext CSV once, writes data/password_history.enc.csv with the
Previous_Password column encrypted, and never prints a password. After this
the app reads only the encrypted file; the plaintext CSV can be deleted.
"""

import csv
import sys
from pathlib import Path

from keystone import crypto_store
from keystone.history import DB_FILE, FIELDS

ROOT = Path(__file__).resolve().parent
DEFAULT_CSV = ROOT / "data" / "import" / "CYB3038_Password_History_Dataset.csv"


def main(argv):
    new_key = "--new-key" in argv
    paths = [a for a in argv if not a.startswith("--")]
    src = Path(paths[0]) if paths else DEFAULT_CSV
    if not src.exists():
        sys.exit(f"Can't find the dataset at {src}.\nPut the CSV there, or run: python setup_data.py <path-to-csv>")

    with src.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    missing = [c for c in FIELDS if c not in (rows[0].keys() if rows else [])]
    if missing:
        sys.exit(f"The CSV is missing these columns: {', '.join(missing)}")

    if new_key or not crypto_store.KEY_FILE.exists():
        crypto_store.generate_key_file()
        print(f"Created a new key: {crypto_store.KEY_FILE.relative_to(ROOT)}")
    else:
        print(f"Using the existing key: {crypto_store.KEY_FILE.relative_to(ROOT)}")

    for r in rows:
        r["Previous_Password"] = crypto_store.encrypt(r["Previous_Password"])
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    with DB_FILE.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows({k: r[k] for k in FIELDS} for r in rows)

    users = len({r["Username"].lower() for r in rows})
    print(f"Encrypted {len(rows)} history records for {users} users -> {DB_FILE.relative_to(ROOT)}")
    print("The app reads only the encrypted file. You can delete the plaintext CSV now.")


if __name__ == "__main__":
    main(sys.argv[1:])
