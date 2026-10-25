"""How Keystone decides a new password is "too similar" to an old one.

People reuse passwords by changing the smallest possible thing: the number on
the end (Summer2024! -> Summer2025!), the case (summer2024!), or a look-alike
symbol (Summ3r2024!). An attacker who has one old password tries exactly those
changes first. So the comparison undoes them before comparing:

  1. lowercase everything
  2. strip the digits and symbols off the start and the end
  3. undo common leetspeak swaps (0->o, @->a, $->s, 1/!/l->i, 3->e, 5->s, 7->t, 4->a)
  4. drop anything left that isn't a letter

That leaves the "base" (Summer2024! -> "summer"). Two passwords are too
similar when any of these is true:
  - the bases match
  - the new base is built on the old base (the old base, 5+ letters, appears
    inside the new one)
  - the raw passwords are 3 or fewer single-character edits apart
    (Levenshtein distance, case-insensitive)

Each rule returns a reason code. The UI turns the code into a plain sentence
and never shows the old password itself.
"""

import re

# "1", "!" and "|" can stand for i or l, so l and i are treated as the same letter.
LEET = str.maketrans({"0": "o", "@": "a", "$": "s", "1": "i", "!": "i", "l": "i",
                      "3": "e", "5": "s", "7": "t", "4": "a", "|": "i"})
MAX_EDITS = 3
MIN_BASE = 5


def base(password):
    p = password.lower().strip()
    p = re.sub(r"^[^a-z]+|[^a-z]+$", "", p)
    p = p.translate(LEET)
    return re.sub(r"[^a-z]", "", p)


def edit_distance(a, b, cap=MAX_EDITS + 1):
    """Levenshtein distance, stopping early once it passes `cap`."""
    if abs(len(a) - len(b)) >= cap:
        return cap
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        if min(cur) >= cap:
            return cap
        prev = cur
    return prev[-1]


def compare(new, old):
    """Return a reason code if `new` is a reuse or too close to `old`."""
    if new == old:
        return "exact"
    if new.lower() == old.lower():
        return "case_only"
    nb, ob = base(new), base(old)
    if nb and nb == ob:
        if re.sub(r"[^a-z]+$", "", new.lower()) == re.sub(r"[^a-z]+$", "", old.lower()):
            return "ending_only"
        return "lookalike"
    if len(ob) >= MIN_BASE and ob in nb:
        return "built_on"
    if edit_distance(new.lower(), old.lower()) <= MAX_EDITS:
        return "few_edits"
    return None
