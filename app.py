"""Keystone: a usable password-change screen.

Run:  python app.py   (or double-click start.bat)
Then open http://127.0.0.1:5000

This file is the web layer only. It passes what the user typed to
keystone.evaluate and sends back labels and sentences. It never imports the
crypto module and never sees a stored password.
"""

import sys
import threading
import webbrowser

from flask import Flask, jsonify, render_template, request

from keystone import rules
from keystone.crypto_store import KeyMissingError
from keystone.evaluate import CHECKS, evaluate, suggest_passphrase
from keystone.history import HistoryStore

MAX_INPUT = 1024  # anything longer is cut before checking; the UI still reports the real length

app = Flask(__name__)

try:
    store = HistoryStore()
    store.account_status("")  # touch the data once so setup problems show at launch
except (FileNotFoundError, KeyMissingError) as exc:
    sys.exit(f"Keystone can't start: {exc}")


@app.get("/")
def index():
    return render_template("index.html", checks=CHECKS, min_len=rules.MIN_LEN,
                           max_len=rules.MAX_LEN, passphrase_len=rules.PASSPHRASE_LEN)


@app.post("/api/check")
def check():
    data = request.get_json(silent=True) or {}
    mode = data.get("mode") if data.get("mode") in ("live", "deep", "submit") else "live"
    result = evaluate(store,
                      str(data.get("username", ""))[:MAX_INPUT],
                      str(data.get("password", ""))[:MAX_INPUT],
                      str(data.get("confirm", ""))[:MAX_INPUT],
                      mode)
    return jsonify(result)


@app.post("/api/suggest")
def suggest():
    data = request.get_json(silent=True) or {}
    return jsonify({"passphrase": suggest_passphrase(store, str(data.get("username", ""))[:MAX_INPUT])})


@app.after_request
def no_cache(resp):
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


if __name__ == "__main__":
    url = "http://127.0.0.1:5000"
    print(f"Keystone is running at {url}  (press Ctrl+C to stop)")
    if "--no-browser" not in sys.argv:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=5000, debug=False)
