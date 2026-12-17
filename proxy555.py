#!/usr/bin/env python3
"""Pho Thu Taw 555 proxy.
Option A: login with 555 user account to fetch livedata/livescore (finished results).
Credentials from env PTT555_USER / PTT555_PASS (never hardcode in client JS).
Run: PTT555_USER=... PTT555_PASS=... python3 proxy555.py  (port 8765)"""
import json, urllib.request, gzip, time, os, threading, hashlib, secrets
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

BASE = "https://api.555mix.com/api"
CACHE = {"data": None, "at": 0, "error": None}
TTL = 4
LAST_GOOD = {}
TOKEN = {"value": None, "exp": 0}
LOCK = threading.Lock()

def http_json(path, method="GET", body=None, auth=False):
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
    if auth:
        headers["Authorization"] = "Bearer " + (TOKEN.get("value") or "")
    data_bytes = None
    if body is not None:
        data_bytes = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{BASE}{path}", data=data_bytes, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=25) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        return json.loads(raw.decode("utf-8", "ignore"))

def ensure_token(force=False):
    now = time.time()
    if not force and TOKEN.get("value") and TOKEN.get("exp", 0) > now + 60:
        return TOKEN["value"]
    user = os.environ.get("PTT555_USER", "").strip()
    pw = os.environ.get("PTT555_PASS", "").strip()
    if not user or not pw:
        return None
    try:
        d = http_json("/auth/user/login", method="POST", body={"username": user, "password": pw})
        tok = d.get("accessToken") or d.get("token") or ""
        if tok:
            TOKEN["value"] = tok
            # exp is 86400s (24h) in sample token; refresh conservatively every 12h
            TOKEN["exp"] = now + 12 * 3600
            return tok
    except Exception:
        return None
    return None

def fetch_collection_last(name):
    for attempt in range(3):
        try:
            data = http_json(f"/collections/last/{name}")
            if isinstance(data.get("matches"), list) and len(data["matches"]) > 0:
                LAST_GOOD[name] = data
                return data
            LAST_GOOD[name] = data
            return data
        except Exception:
            time.sleep(1.2)
    if name in LAST_GOOD:
        return LAST_GOOD[name]
    return {"error": "fetch failed"}

def fetch_with_token(path):
    tok = ensure_token()
    if not tok:
        return None
    try:
        return http_json(path, auth=True)
    except Exception:
        # token may have expired; force relogin once
        tok2 = ensure_token(force=True)
        if tok2:
            try:
                return http_json(path, auth=True)
            except Exception:
                return None
        return None

def normalize_livedata(payload):
    """livedata: {matches:[...]} ; livescore: [{matches:[...]}, ...] -> flat matches list"""
    matches = []
    if isinstance(payload, dict) and isinstance(payload.get("matches"), list):
        matches = payload["matches"]
    elif isinstance(payload, list):
        for chunk in payload:
            if isinstance(chunk, dict) and isinstance(chunk.get("matches"), list):
                matches.extend(chunk["matches"])
    return matches

def fetch555():
    out = {}
    out["all"] = fetch_collection_last("all")
    out["singlebet"] = fetch_collection_last("singlebet")
    # Option A: authenticated livedata + livescore for finished results (best-effort)
    live = fetch_with_token("/collections/livedata")
    live_matches = normalize_livedata(live) if live is not None else []
    score = fetch_with_token("/collections/livescore")
    score_matches = normalize_livedata(score) if score is not None else []
    # Merge by id: livescore covers today+yesterday (211 matches), livedata is today (51).
    # Prefer livescore entry when finished/score present.
    by_id = {}
    order = []
    for m in live_matches:
        if isinstance(m, dict) and m.get("id") is not None:
            by_id[m["id"]] = m; order.append(m["id"])
    for m in score_matches:
        if isinstance(m, dict) and m.get("id") is not None:
            if m["id"] not in by_id:
                by_id[m["id"]] = m; order.append(m["id"])
            else:
                # Prefer finished/score-bearing copy
                cur = by_id[m["id"]]
                if m.get("finished") or m.get("homeScore") is not None:
                    by_id[m["id"]] = m
    merged = [by_id[i] for i in order]
    if merged:
        out["livedata"] = {"matches": merged}
        LAST_GOOD["livedata"] = out["livedata"]
    elif "livedata" in LAST_GOOD:
        out["livedata"] = LAST_GOOD["livedata"]
    else:
        out["livedata"] = {"matches": []}
    return out


# ---------- Server-side account store (cross-device sync) ----------
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "server_data.json")
STORE_LOCK = threading.Lock()

def _hash_pw(pw, salt):
    return hashlib.pbkdf2_hmac('sha256', str(pw).encode(), str(salt).encode(), 100000).hex()

def _seed_store():
    seed_users = [
        (1, 'admin', 'admin123', 'admin', 1000000, '-'),
        (2, 'agent', 'agent123', 'agent', 500000, 'admin'),
        (3, 'user1', 'user123', 'user', 50000, 'agent'),
        (5, 'ptt0001', '111111', 'user', 50000, 'agent'),
        (4, 'user2', 'user123', 'user', 20000, 'agent'),
    ]
    users = {}
    for uid, un, pw, role, credit, agent in seed_users:
        salt = secrets.token_hex(8)
        users[un] = {"id": uid, "username": un, "salt": salt, "passHash": _hash_pw(pw, salt),
                     "role": role, "credit": credit, "agent": agent, "points": 0}
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    wallet = [
        {"id": 1, "user": "user1", "by": "agent", "amount": 50000, "type": "credit", "note": "Agent filled", "date": now},
        {"id": 11, "user": "ptt0001", "by": "agent", "amount": 50000, "type": "credit", "note": "Agent filled", "date": now},
        {"id": 2, "user": "user2", "by": "agent", "amount": 20000, "type": "credit", "note": "Agent filled", "date": now},
        {"id": 3, "user": "agent", "by": "admin", "amount": 500000, "type": "credit", "note": "Admin filled", "date": now},
    ]
    return {"users": users, "bets": [], "wallet": wallet, "tokens": {}}

def load_store():
    try:
        if os.path.isfile(DATA_FILE):
            with open(DATA_FILE, encoding='utf-8') as f:
                d = json.load(f)
            if isinstance(d, dict) and "users" in d:
                return d
    except Exception:
        pass
    s = _seed_store()
    save_store(s)
    return s

def save_store(s):
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding='utf-8') as f:
        json.dump(s, f, ensure_ascii=False)
    os.replace(tmp, DATA_FILE)

STORE = load_store()

def _send_json(self, code, obj):
    body = json.dumps(obj, ensure_ascii=False).encode()
    self.send_response(code)
    self.send_header("Content-Type", "application/json; charset=utf-8")
    self.send_header("Access-Control-Allow-Origin", "*")
    self.send_header("Cache-Control", "no-store")
    self.end_headers()
    self.wfile.write(body)

def _auth_username(self):
    h = self.headers.get("Authorization", "")
    if h.startswith("Bearer "):
        tok = h[7:].strip()
        with STORE_LOCK:
            return STORE.get("tokens", {}).get(tok)
    return None

class H(SimpleHTTPRequestHandler):
    def guess_type(self, path):
        if path.split('?')[0].endswith('manifest.json'):
            return 'application/manifest+json'
        return super().guess_type(path)
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Pragma", "no-cache")
        super().end_headers()
    def do_POST(self):
        routes = ("/api/auth/login", "/api/push")
        if not any(self.path.startswith(r) for r in routes):
            self.send_response(404); self.end_headers(); return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length > 0 else b"{}"
            payload = json.loads(raw.decode("utf-8", "ignore") or "{}")
        except Exception:
            _send_json(self, 400, {"ok": False, "error": "bad json"}); return
        if self.path.startswith("/api/auth/login"):
            uname = str(payload.get("username") or "").strip()
            pw = str(payload.get("password") or "")
            with STORE_LOCK:
                u = STORE["users"].get(uname)
                if not u or _hash_pw(pw, u.get("salt", "")) != u.get("passHash"):
                    _send_json(self, 401, {"ok": False, "error": "invalid credentials"}); return
                tok = secrets.token_hex(24)
                STORE.setdefault("tokens", {})[tok] = uname
                save_store(STORE)
                _send_json(self, 200, {"ok": True, "username": uname, "role": u.get("role"),
                                        "credit": u.get("credit", 0), "token": tok})
            return
        if self.path.startswith("/api/push"):
            uname = _auth_username(self)
            if not uname:
                _send_json(self, 401, {"ok": False, "error": "unauthorized"}); return
            with STORE_LOCK:
                u = STORE["users"].get(uname)
                if not u:
                    _send_json(self, 404, {"ok": False, "error": "user not found"}); return
                bets = payload.get("bets") or []
                wallet = payload.get("wallet") or []
                # keep only this user's slice; force owner field
                clean_bets = [dict(b, user=uname) for b in bets if isinstance(b, dict)]
                clean_wallet = [dict(w, user=uname) for w in wallet if isinstance(w, dict)]
                STORE["bets"] = [b for b in STORE.get("bets", []) if b.get("user") != uname] + clean_bets
                STORE["wallet"] = [w for w in STORE.get("wallet", []) if w.get("user") != uname] + clean_wallet
                if isinstance(payload.get("credit"), (int, float)):
                    u["credit"] = payload["credit"]
                save_store(STORE)
                _send_json(self, 200, {"ok": True, "credit": u.get("credit", 0),
                                        "bets": len(clean_bets), "wallet": len(clean_wallet)})
            return
    def do_GET(self):
        if self.path.startswith("/api555"):
            now = time.time()
            with LOCK:
                need = CACHE["data"] is None or now - CACHE["at"] > TTL
                if need:
                    try:
                        CACHE["data"] = fetch555(); CACHE["error"] = None
                    except Exception as e:
                        CACHE["error"] = str(e)
                    CACHE["at"] = now
                data = CACHE["data"]
            body = json.dumps(data, ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path.startswith("/api/config"):
            cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
            try:
                with open(cfg_path, encoding="utf-8") as f:
                    cfg = json.load(f)
            except Exception:
                cfg = {}
            _send_json(self, 200, cfg); return
        if self.path.startswith("/api/me"):
            uname = _auth_username(self)
            if not uname:
                _send_json(self, 401, {"ok": False, "error": "unauthorized"}); return
            with STORE_LOCK:
                u = STORE["users"].get(uname)
                if not u:
                    _send_json(self, 404, {"ok": False, "error": "user not found"}); return
                data = {"ok": True, "username": uname, "role": u.get("role"), "credit": u.get("credit", 0),
                        "bets": [b for b in STORE.get("bets", []) if b.get("user") == uname],
                        "wallet": [w for w in STORE.get("wallet", []) if w.get("user") == uname]}
            _send_json(self, 200, data); return
        return super().do_GET()
    def log_message(self, *a):
        pass

if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    ensure_token()  # warm login at boot
    _port = int(os.environ.get("PORT", "8765"))
    _host = os.environ.get("HOST", "0.0.0.0")
    print(f"Pho Thu Taw server on http://{_host}:{_port}/user.html (555 proxy at /api555, livedata token=" + ("on" if TOKEN.get("value") else "off") + ")")
    ThreadingHTTPServer((_host, _port), H).serve_forever()
