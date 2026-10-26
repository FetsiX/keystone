# Reflection

**Freedom Excel** · CYB3038 HCI: Usable Security · Keystone

## HCI/UX decisions
The main HCI choice I'd point to is the checklist that's shown before you type and updates live as you
type. It works with the user's thought process and directs them toward creating a password that will pass.
It's not a guessing game. This kind of guidance is extremely taken for granted, but it's almost a necessity
at this point. It seems like a matter of convenience, but knowing what's required of you is an essential
part of any process nowadays, and it's always overlooked.

## How it reduces security fatigue
It gives the user a bare minimum expectation. Because of that there's minimal room for human error. It's
a checklist, so it makes things very concrete and transparent to the user. Instead of an ambiguous game of
cat and mouse it's pretty straightforward.

## How "too similar" was decided
Too similar means the password gets broken down to the part that actually matters. If the old password is
PurpleDog!2026 and you change the number or throw in a zero for an o, the rest of it is still purple dog.
So Keystone lowercases both passwords, strips the numbers and symbols off the ends and undoes look-alike
swaps like 0 for o. Then it compares the word underneath. If you delete the 7 and add two 8s, the base is
still purpledog, so it gets caught. It also catches a new password that's built on an old one with extra
letters added, and anything that's 3 or fewer single-character changes away from an old password.

## Security vs usability tradeoffs
Security and usability naturally pull against each other. Here I was trying to let somebody make a
password that wouldn't be absolute havoc to remember but is still complex enough to be secure. If a user
just generates a passphrase that's simple enough, but they're not the ones remembering it. It's probably
kept in a browser or a password manager. But if you want to use your son's first name and a few numbers,
now you need to throw extra characters in there, and it's a whole other process of "will I be able to
remember this?" If you don't want to keep it in a password manager you're kind of dead to rights.

## The usability test and what changed
My roommate Mark's experience was a good example of how human error and hastiness can tug on a system.
He had all the details in front of him for how the password would be checked, but naturally we overlook
things and just think "I need to make a password that's very simple." He skimmed the checklist, typed
"avocado toast" and it took him 3 tries. After it finally went through he asked "So what now?"

So I made two changes. The character rule now says what's missing in plain words ("Add a capital letter or
a number") with ABC, abc, 123 and #! chips that check off as you type, so a skimmer can see it at a glance.
And the success screen now says "You're all set" and that there's nothing else to do on the page.

Slowing down the process with the checklist and the warnings isn't for nothing. It's actually pretty
useful, especially when time is a factor and people have to get to work, they're rushing or they're having
a bad day. Helping people as much as possible is important no matter how tedious it might look.

## What I'd improve for a real organization
I'd connect it to a real directory, particularly Active Directory. A company is going to have a standard, a
rule set that's probably more strict and less ambiguous. At a lot of companies you wouldn't even be able to
reset your password yourself. It would go through the IT team or other channels, because letting users
change credentials on their own is a bit risky.

## How the history was encrypted and decrypted
Each old password is scrambled with a secret key using Fernet before it's stored, so the data file only
holds scrambled text. The app unscrambles the old passwords one at a time, only while it's comparing them,
and never shows them or saves them unscrambled. This is essential security practice, because keeping the
passwords in plain English would be a major security flaw.

## Where the crypto lives
The crypto lives in crypto_store.py. Nothing else has access to the key, so encryption and decryption are
kept to that one file, separate from the screen. The key isn't in the code either. It's in its own keys
file.

## Why production uses salted hashing instead
Encryption can be reversed by anyone who steals the key. A hash can't be reversed at all. It's one-way,
so the system never stores the real password. At sign-in it hashes what you typed and compares the two
hashes. The salt is extra random data added to each password before it's hashed, so two people with the
same password still end up with different hashes, and attackers can't use precomputed tables to crack them.

## What security info was intentionally hidden
Something major I focused on hiding from the user was the old passwords, because that's a very dangerous
game to play with a threat actor who can work off of that information. The app also never says whose
password matched or whether a username exists. In this version there's no limit on tries, but in another
version I'd have a limit and not show how many tries you have left. That takes a little away from the user
experience, not for the sake of inconvenience but for the sake of security.
