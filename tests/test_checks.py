"""Run with:  python -m unittest discover tests

Works on a temporary copy of the encrypted history, so accepted test
passwords never land in the real data file.
"""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from keystone import crypto_store, similarity  # noqa: E402
from keystone.evaluate import evaluate, suggest_passphrase  # noqa: E402
from keystone.history import DB_FILE, HistoryStore  # noqa: E402


class KeystoneTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copy(DB_FILE, self.tmp / "db.csv")
        self.store = HistoryStore(self.tmp / "db.csv")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def submit(self, user, pw, confirm=None):
        return evaluate(self.store, user, pw, pw if confirm is None else confirm, "submit")

    def failed(self, result):
        return {c["id"] for c in result["checks"] if c["state"] == "fail"}

    # ---- data protection ----
    def test_no_plaintext_in_data_file(self):
        text = DB_FILE.read_text(encoding="utf-8")
        for pw in ["PurpleDog!2023", "Summer2024!", "Welcome123!", "SharedOffice#24"]:
            self.assertNotIn(pw, text)

    def test_tampered_token_is_rejected(self):
        token = crypto_store.encrypt("hello")
        bad = token[:-4] + ("AAAA" if not token.endswith("AAAA") else "BBBB")
        with self.assertRaises(crypto_store.DecryptError):
            crypto_store.decrypt(bad)

    def test_results_never_contain_old_passwords(self):
        r = evaluate(self.store, "jsmith", "PurpleDog!2027", "", "deep")
        self.assertNotIn("PurpleDog!20", str(r))

    # ---- history + similarity ----
    def test_exact_reuse(self):
        self.assertIn("history", self.failed(self.submit("jsmith", "PurpleDog!2026")))

    def test_number_bump_is_too_similar(self):
        self.assertEqual(similarity.compare("PurpleDog!2027", "PurpleDog!2026"), "ending_only")

    def test_leetspeak_is_too_similar(self):
        self.assertEqual(similarity.compare("Purp1eD0g!2026", "PurpleDog!2026"), "lookalike")

    def test_case_change_is_too_similar(self):
        self.assertEqual(similarity.compare("purpledog!2026", "PurpleDog!2026"), "case_only")

    def test_built_on_old(self):
        self.assertEqual(similarity.compare("PurpleDogParade#1", "PurpleDog!2026"), "built_on")

    def test_unrelated_is_fine(self):
        self.assertIsNone(similarity.compare("Tiger lamp orbit 9", "PurpleDog!2026"))

    def test_accepted_password_becomes_history(self):
        self.assertEqual(self.submit("jsmith", "Tiger lamp orbit 9")["status"], "accepted")
        self.assertIn("history", self.failed(self.submit("jsmith", "Tiger lamp orbit 9")))

    # ---- breached / shared ----
    def test_breached_in_dataset(self):
        self.assertIn("breached", self.failed(self.submit("jsmith", "Qwerty!2025")))

    def test_close_to_breached(self):
        self.assertIn("breached", self.failed(self.submit("jsmith", "Welcome126!")))

    def test_other_users_password_is_generic(self):
        r = self.submit("jsmith", "SharedOffice#24")
        self.assertIn("breached", self.failed(r))
        self.assertNotIn("pmoore", str(r))
        self.assertNotIn("rhall", str(r))

    def test_common_list(self):
        self.assertIn("predictable", self.failed(self.submit("jsmith", "iloveyou12345")))

    # ---- basic rules ----
    def test_too_short(self):
        self.assertIn("length", self.failed(self.submit("jsmith", "Ab1!xyz")))

    def test_too_long(self):
        r = self.submit("jsmith", "Zq9!" * 50)
        self.assertIn("length", self.failed(r))
        self.assertIn("200", r["problems"][0]["message"] + str(r["problems"]))

    def test_variety_needed_when_short(self):
        self.assertIn("variety", self.failed(self.submit("jsmith", "tigerlamporb")))

    def test_passphrase_skips_variety(self):
        self.assertEqual(self.submit("jsmith", "tiger lamp orbit cove")["status"], "accepted")

    def test_username_in_password(self):
        self.assertIn("username", self.failed(self.submit("jsmith", "Smith-loves-tacos-9")))

    def test_patterns(self):
        for pw in ["Summer2026!xyz", "qwerty-tiger-lamp", "abcd-tiger-lamp9", "Tigerrrrr-lamp1", "Welcome!abc99"]:
            self.assertIn("predictable", self.failed(self.submit("jsmith", pw)), pw)

    # ---- unexpected but reasonable ----
    def test_empty_everything(self):
        r = self.submit("", "")
        self.assertEqual(r["status"], "rejected")
        self.assertEqual([p["id"] for p in r["problems"]], ["username_empty", "password_empty"])

    def test_unknown_and_locked_get_same_message(self):
        unknown = self.submit("nobody", "Tiger lamp orbit 9")["problems"][0]["message"]
        locked = self.submit("bthomas", "Tiger lamp orbit 9")["problems"][0]["message"]
        disabled = self.submit("dmartinez", "Tiger lamp orbit 9")["problems"]
        self.assertEqual(unknown, locked)
        self.assertNotIn("dmartinez", str(disabled))

    def test_username_case_and_spaces(self):
        self.assertEqual(self.submit("  JSmith ", "Tiger lamp orbit 9")["status"], "accepted")

    def test_leading_trailing_space(self):
        r = self.submit("jsmith", " Tiger lamp orbit 9 ")
        self.assertEqual(r["status"], "rejected")
        self.assertEqual(r["problems"][0]["action"], "trim")

    def test_confirm_mismatch(self):
        r = self.submit("jsmith", "Tiger lamp orbit 9", "Tiger lamp orbit 8")
        self.assertEqual([p["id"] for p in r["problems"]], ["confirm"])

    def test_several_mistakes_most_serious_first(self):
        r = self.submit("jsmith", "Welcome123!", "nope")
        ids = [p["id"] for p in r["problems"]]
        self.assertEqual(ids[0], "breached")
        self.assertIn("confirm", ids)

    def test_suggestion_passes(self):
        phrase = suggest_passphrase(self.store, "jsmith")
        self.assertEqual(self.submit("jsmith", phrase)["status"], "accepted")


if __name__ == "__main__":
    unittest.main()
