# Keystone: Usable Password Security Application

**Student:** Freedom Excel
**Course:** CYB3038 HCI: Usable Security, Johnson & Wales University
**Language:** Python 3.9+ (Flask web app; the screen is HTML, CSS and a little JavaScript)

Keystone is the "change your password" screen for an organization. You enter your username and a new
password, and it checks the password while you type. It tells you exactly what to fix and gives a clear
**You're all set** or **things to fix** result. Old passwords are stored encrypted, and the screen
never shows them to anyone.

---

## Quick start (Windows)

1. Unzip the folder.
2. Double-click **`start.bat`**.
3. Your browser opens to **http://127.0.0.1:5000**. If it doesn't, open that address yourself.

`start.bat` installs the two libraries, sets up the encrypted history if it isn't there yet, and starts the
app. Close the black window (or press Ctrl+C in it) to stop.

### Manual start (any OS)

```
python -m pip install -r requirements.txt
python setup_data.py          # only needed if data/password_history.enc.csv is missing
python app.py
```

### Try these

| Username | Try typing | What happens |
|---|---|---|
| `jsmith` | `PurpleDog!2027` | Rejected: too close to an old password (only the number changed) |
| `jsmith` | `Purp1eD0g!2026` | Rejected: look-alike swaps (1 for l, 0 for o) don't count as different |
| `jsmith` | `Welcome126!` | Rejected: almost identical to a known breached password |
| `jsmith` | `SharedOffice#24` | Rejected: already in use elsewhere in the organization (it never says by whom) |
| `kmiller` | `Summer2026!` | Several problems at once, most serious first |
| `bthomas` | anything | Locked account: a "contact the IT Help Desk" message |
| `jsmith` | press **Suggest a passphrase**, then **Use this** | Accepted |

---

## Required software

- Python 3.9 or newer (https://www.python.org/downloads/)
- `flask` (web server) and `cryptography` (encryption), both listed in `requirements.txt`
- Any modern browser

---

## How the password-history database is loaded

1. The course dataset (`CYB3038_Password_History_Dataset.csv`) is imported **once** by `setup_data.py`.
   It reads the CSV, creates a random key in `keys/history.key` (unless one exists), encrypts the
   `Previous_Password` column, and writes **`data/password_history.enc.csv`**.
2. The app loads only that encrypted file at startup (`keystone/history.py`). Nothing is hard-coded.
3. Passwords are decrypted in memory **only while a check is running**, one at a time, and are never
   logged, printed or sent to the browser.
4. When a new password is accepted, it is encrypted and added to the file, so it counts as history next time.

To re-import the original CSV (for example, to reset the history after testing):

```
python setup_data.py path\to\CYB3038_Password_History_Dataset.csv
```

Add `--new-key` to replace the key as well. The plaintext CSV is **not** included in this zip; the app
doesn't need it.

---

## Where the security pieces live

| File | Job |
|---|---|
| `keystone/crypto_store.py` | **The only file that touches the key or encrypts/decrypts.** Fernet (AES-128-CBC + HMAC-SHA256), so an edited value fails to decrypt instead of returning garbage. |
| `keystone/history.py` | Loads the encrypted database. Callers pass in a check function and get back only the answer, never a list of passwords. |
| `keystone/similarity.py` | Decides "too similar" (see below). |
| `keystone/rules.py` | Length, character types, username, predictable patterns. |
| `keystone/evaluate.py` | Runs all checks and turns results into plain sentences and the "next step." |
| `app.py` | Web layer only. It never imports the crypto module. |
| `templates/`, `static/` | The screen. All rules run on the server, so the browser can't be tricked into skipping one. |
| `data/*.txt` | Policy word lists (common passwords, predictable words, keyboard rows, passphrase words). Edit these to tune the policy without touching code. |

**The key** is never in the source code. The app reads it from the `KEYSTONE_KEY` environment variable if
that's set (how a real deployment would pass it in from a secrets vault), otherwise from `keys/history.key`.
The key file is included in this zip only so the app runs for grading; it is excluded from version control
(`.gitignore`).

---

## Password policy and why

| Rule | Setting | Reason |
|---|---|---|
| Length | 12 to 64 characters, spaces and any characters allowed | Length is the strongest single factor. NIST SP 800-63B-4 says allow at least 64 and allow spaces. |
| Character types | Under 16 characters: 3 of 4 (upper, lower, number, symbol). 16+: not required | The assignment requires character rules; NIST says long passphrases shouldn't be forced into them. This meets both. |
| Username | Can't contain the username or the surname part (agarcia: "agarcia", "garcia") | The first thing someone would guess. Case and look-alike symbols are ignored. |
| Predictable | Common passwords (10,000-entry list), common base words (password, welcome, seasons, months, department names), season/month + year, keyboard walks (qwerty, asdf), sequences (abcd, 1234), 4+ repeats | These are the first guesses in any real attack. |
| Reuse / too similar | Checked against your own history (see below) | People "change" a password by bumping a number. |
| Breached | Any password marked Compromised in the dataset (or within a few characters of one), the common list, and any password already used by someone else in the organization | Attackers already have these. |

### How "too similar" is decided

Before comparing, both passwords are lowercased, the numbers and symbols at the start and end are
stripped, and common look-alike swaps are undone (0 to o, @ to a, $ to s, 1 / ! / l to i, 3 to e, 5 to s,
7 to t, 4 to a). That leaves the base word (`Summer2024!` becomes `summer`). A new password is too similar
to an old one if:

- the base words match (`PurpleDog!2027` vs `PurpleDog!2026`), or
- the new base contains an old base of 5+ letters (`PurpleDogParade#1`), or
- the two are 3 or fewer single-character edits apart (Levenshtein distance), ignoring case.

The message explains the pattern ("only the numbers or symbols changed") but never shows the old password,
its date, or whose it was.

---

## Tests

```
python -m unittest discover tests
```

27 tests cover every rule above, plus the "unexpected but reasonable" cases: empty fields, unknown and
locked usernames, a 200-character password, leading/trailing spaces, mismatched confirmation, several
mistakes at once, and checks that no old password appears in the data file or in any response. The tests
run on a temporary copy of the database.

---

## Known limitations

- **Reversible encryption, not hashing.** The assignment requires encrypt/decrypt. A production system
  would store salted, slow hashes (Argon2id, scrypt or bcrypt) and compare hashes. "Too similar" checks
  would then be limited to the moment of a password change, when the old password is typed in.
- **No sign-in in front of it.** In a real deployment this screen sits behind sign-in, so the username
  would come from the session. Here anyone can type any username. Unknown, locked and disabled accounts
  get the same message, but the live checks still behave slightly differently for active accounts.
- **No rate limiting.** A real version would limit attempts per account.
- **Offline breach list.** The breached check uses the dataset plus a 10,000-entry common list. A real
  version would add a Have I Been Pwned range check.
- **The key ships with the app** for grading convenience (see above).
- Accepted test passwords are saved to the history. Run `python setup_data.py` to reset.
- Similarity rules are heuristics: they catch the common tricks, not every possible variation.
- Runs locally on one machine (127.0.0.1); it isn't meant to be exposed to a network as is.

---

## Sources

- NIST SP 800-63B-4, Digital Identity Guidelines (2025): https://csrc.nist.gov/pubs/sp/800/63/B/4/final
- Ur et al., "Design and Evaluation of a Data-Driven Password Meter," CHI 2017:
  https://inspire.cs.duke.edu/publications/chi17/chi17-paper.pdf
- Stanton et al., "Security Fatigue," IEEE IT Professional 2016 (NIST):
  https://www.nist.gov/news-events/news/2016/10/security-fatigue-can-cause-computer-users-feel-hopeless-and-act-recklessly
- OWASP Password Storage Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
- OWASP Authentication Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html
- GOV.UK Design System, Error summary: https://design-system.service.gov.uk/components/error-summary/
- Common-password list: SecLists `10k-most-common.txt` (Daniel Miessler)
- Passphrase words: EFF Short Wordlist: https://www.eff.org/dice
- Fernet specification: https://cryptography.io/en/latest/fernet/

---

## AI assistance

AI was allowed on this one (it's in the course Coding Support Guide), so I used Claude as a coding partner.
It wrote and tested most of the code, set up the encryption and the test suite, and helped me find the
research. The calls were mine though. I picked the name, the stack, the password rules and how "too
similar" works from the options it laid out, and I decided what to change after Mark tested it. The
reflection and the usability notes are my own words, cleaned up a little with AI help.

---

## What's in this zip

```
Keystone/
  start.bat, app.py, setup_data.py, requirements.txt, README.md
  keystone/        checks, similarity, history loader, crypto module
  templates/ static/   the screen
  data/            encrypted history + policy word lists
  keys/            encryption key (see "Where the security pieces live")
  tests/           automated tests
  docs/
    screenshots/   the finished app
    usability-test.md   what happened in the usability test and the two changes it led to
    reflection.md       written reflection
```
