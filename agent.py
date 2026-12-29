#!/usr/bin/env python3
"""Sweater Sidekick — a tiny personal agent for Fly.io Hack-mas 2026.

Lives on a Fly.io Sprite (persistent disk for notes) and calls a model
through a Sprites connector (managed OpenRouter), so no API key ever
enters the Sprite. Python standard library only.

Env:
  GATEWAY_BASE_URL  connector gateway base URL (from
                    `sprite-env connectors find openrouter` inside the Sprite)
  CONNECTOR_PATH    path appended to the gateway base URL
                    (default /v1/chat/completions; check the connector's
                    usage_snippet and adjust if it differs)
  MODEL             model id to request through the connector
  PORT              listen port (default 8080)
  NOTES_FILE        where recipient notes persist (default ./notes.json)

Without GATEWAY_BASE_URL/MODEL it runs in clearly-labelled DEMO MODE with
a local canned reply, so the page can be tested anywhere. Demo mode does
NOT use a connector and must not be submitted as-is.
"""
import html
import json
import os
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

GATEWAY = os.environ.get("GATEWAY_BASE_URL", "").rstrip("/")
PATH = os.environ.get("CONNECTOR_PATH", "/v1/chat/completions")
MODEL = os.environ.get("MODEL", "")
PORT = int(os.environ.get("PORT", "8080"))
NOTES_FILE = os.environ.get("NOTES_FILE", "notes.json")
COOLDOWN_S = 15          # global cooldown: protects the $1 welcome credit
MAX_INPUT = 200
_last_call = 0.0

PAGE = """<!doctype html><html><head><meta charset="utf-8">
<title>Sweater Sidekick</title>
<style>body{{font-family:system-ui;max-width:640px;margin:2rem auto;padding:0 1rem;
background:#7a1220;color:#fff8ec}}input,button{{font-size:1rem;padding:.5rem}}
.card{{background:#fff8ec;color:#333;border-radius:12px;padding:1rem;margin-top:1rem}}
small{{opacity:.85}}</style></head><body>
<h1>🧶 Sweater Sidekick</h1>
<p>Your personal Hack-mas agent. Tell me who the gift is for and one thing
they love; I remember it on my Sprite and dream up gloriously tacky
ugly-sweater gift ideas through a Sprites connector — no API key on the box.</p>
<form method="post" action="/ask">
<input name="who" maxlength="80" placeholder="Who is it for?" required>
<input name="loves" maxlength="120" placeholder="One thing they love" required>
<button>Ask my agent</button></form>
{result}
<p><small>Mode: {mode} · Notes remembered: {count}</small></p>
</body></html>"""


def load_notes():
    try:
        with open(NOTES_FILE) as f:
            return json.load(f)
    except Exception:
        return []


def save_note(who, loves):
    notes = load_notes()
    notes.append({"who": who, "loves": loves})
    with open(NOTES_FILE, "w") as f:
        json.dump(notes[-50:], f)
    return notes


def ask_connector(who, loves, notes):
    """Call the model via the Sprites connector gateway. No auth header:
    the gateway identifies this Sprite and attaches the stored credential."""
    prompt = (
        f"Gift recipient: {who}. They love: {loves}. "
        f"Past notes I remember: {json.dumps(notes[-5:])}. "
        "Reply with exactly 3 gloriously tacky ugly-sweater gift ideas "
        "(one line each) and one short funny greeting-card line."
    )
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 160,
        "temperature": 0.8,
    }).encode()
    req = urllib.request.Request(
        GATEWAY + PATH, data=body,
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read())
    return data["choices"][0]["message"]["content"]


def demo_reply(who, loves):
    return (f"DEMO MODE (no connector configured yet):\n"
            f"1. A sweater with {loves} knitted in blinking LED thread for {who}.\n"
            f"2. Matching {loves}-themed socks, deliberately mismatched.\n"
            f"3. A mug that says 'World's Okayest {loves} Fan'.\n"
            f"Card: 'May your holidays be as loud as this sweater, {who}!'")


class Handler(BaseHTTPRequestHandler):
    def _send(self, body, code=200, ctype="text/html; charset=utf-8"):
        raw = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _page(self, result=""):
        mode = "connector (live)" if (GATEWAY and MODEL) else "DEMO MODE"
        self._send(PAGE.format(result=result, mode=mode,
                               count=len(load_notes())))

    def do_GET(self):
        if self.path == "/health":
            self._send(json.dumps({"ok": True,
                                   "connector_configured": bool(GATEWAY and MODEL)}),
                       ctype="application/json")
        else:
            self._page()

    def do_POST(self):
        global _last_call
        length = min(int(self.headers.get("Content-Length", 0)), 4096)
        form = parse_qs(self.rfile.read(length).decode(errors="ignore"))
        who = form.get("who", [""])[0].strip()[:80]
        loves = form.get("loves", [""])[0].strip()[:120]
        if not who or not loves:
            return self._page('<div class="card">Tell me who + what they love.</div>')
        now = time.time()
        if now - _last_call < COOLDOWN_S:
            wait = int(COOLDOWN_S - (now - _last_call)) + 1
            return self._page(f'<div class="card">My knitting needles are '
                              f'cooling down — try again in {wait}s.</div>')
        _last_call = now
        notes = save_note(who, loves)
        try:
            answer = ask_connector(who, loves, notes) if (GATEWAY and MODEL) \
                else demo_reply(who, loves)
        except Exception as e:  # surface connector errors, never crash the demo
            answer = f"Connector call failed ({type(e).__name__}: {e}). " \
                     f"Check GATEWAY_BASE_URL / CONNECTOR_PATH / MODEL."
        safe = html.escape(answer).replace("\n", "<br>")
        self._page(f'<div class="card">{safe}</div>')

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"Sweater Sidekick on 0.0.0.0:{PORT} "
          f"connector={'yes' if GATEWAY and MODEL else 'DEMO MODE'}")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
