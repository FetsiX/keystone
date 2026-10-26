# Usability test

**Date:** Sun 10/25/2026 · **Time:** about 9:20pm · **Tester:** Mark (my roommate)
**Setup:** Keystone running on my laptop. Task given: "Create a password that the system will accept."
**Honest note on method:** I talked with Mark for a couple of minutes during the test, so it wasn't a fully
silent test. The typing part was about 1 minute 30 seconds of him working on his own; the whole thing,
with our conversation, was about 2 minutes. There's no screen recording; these notes are the record.

---

## What happened

| Step | What Mark did | What the app showed |
|---|---|---|
| 1 | Started reading the checklist, then skimmed it and started typing | The 6 requirements, all unchecked |
| 2 | Typed a passphrase, `avocado toast` | Rejected on character variety: only lowercase letters and a space. The message read "Add a upper or number" |
| 3 | Tried a variation: swapped the o's for zeros and added `!` (exact version not written down) | Still not accepted |
| 4 | Capitalized the A | Accepted: "Password changed" |
| 5 | Looked at the success screen | He asked **"So what now?"** |

- **Tries until accepted:** 3
- **Time to success:** about 1.5 minutes of typing (about 2 minutes total)
- **Read the checklist before typing?** Briefly. He started it, then skimmed it and went with his own idea.
- **Quote:** "So what now?" (right after it was accepted)

## What I learned

1. **People skim the rules and go with their own idea first.** Mark's first idea was a passphrase, which is
   exactly what NIST recommends, but at 13 characters it hit the 3-of-4 character rule. The checklist
   told him, but the wording ("Add a upper or number") was clumsy and didn't read like normal English.
2. **The success screen didn't answer "what now?"** He wasn't sure the app was the whole system (the place
   where a password gets checked and set), so when it said "Password changed" he expected something else
   to happen.

---

## What I changed because of it

### Change 1: say what's missing in plain words, and show it at a glance
**The problem I saw:** Mark skimmed the checklist and typed a passphrase that failed the character rule. The
message said "Add a upper or number" and the detail said "2 of 3 types," which was clumsy and confusing
(it really meant 2 of the 4 kinds, and it needs 3).
**The change:** The message now reads "Add a capital letter or a number. Or keep going to 16+ characters and
this rule doesn't apply." Under that rule there are four chips, **ABC · abc · 123 · #! space**, each marked
✓ or ✕ as you type, so someone who skims can see exactly which kind is missing without reading a sentence.
The chips use a symbol plus text, not just color.
**Why it helps:** People skim, so the fix has to work for a skimmer. It cuts the guessing he did on tries 2
and 3, where he changed several things at once instead of the one thing the rule needed.
**Screenshots:** `screenshots/before-1-avocado-toast-wording.jpg` → `screenshots/after-1-avocado-toast-wording.jpg`

### Change 2: answer "So what now?"
**The problem I saw:** After it was accepted, Mark asked "So what now?" The page said "Password changed" but
didn't say he was finished, and he wasn't sure this page was the whole system.
**The change:** The success screen now says **"You're all set"** and "There's nothing else to do here, and
you can close this page," followed by a short "What happens next" box (use it at your next sign-in, your
phone's email and the Wi-Fi will ask once, save it in a password manager). The intro line at the top now
explains what the page is: "This is where you set a new password for your work account... When it's
accepted, you're done."
**Why it helps:** The user always knows what to do next, including when the answer is "nothing."
**Screenshots:** `screenshots/before-2-success-screen.jpg` → `screenshots/after-2-success-screen.jpg`

### What I kept on purpose
Mark's first try, "avocado toast," is the kind of passphrase NIST encourages, but at 13 characters it's
two common words, which is guessable. I kept the 16-character cutoff and let the clearer message do the
work instead of loosening the rule.
