"""Scope local workbench. Run with python app.py. No cloud service or runtime dependencies."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime, timezone
from pathlib import Path
import argparse, secrets, threading, json, webbrowser
from scanner.demo import LABEL, example, demo
from scanner.engine import scan
from scanner.policy import EMPTY, RULES, parse_policy, digest
from scanner.detect import HINTS
from scanner.sources import SafeError, connect, ENGINES, PORTS

ROOT = Path(__file__).resolve().parent
TOKEN = secrets.token_urlsafe(32)
LOCK = threading.RLock()
CANCEL = threading.Event()
JOB = {"status": "idle"}
REPORTS = []
SOURCES = {}
DECISIONS = {}
DEMO = {"engine": "Demo", "label": LABEL}


def public_error(e):
    if isinstance(e, SafeError):
        return str(e)
    if isinstance(e, ImportError):
        return "Driver unavailable. Install the optional adapters and any required system drivers."
    return "Could not inspect this source. Check the engine, reader permissions, connection settings, TLS and database format."


def update(**kw):
    with LOCK:
        JOB.update(kw)


def start(config, policy, mode):
    with LOCK:
        if JOB["status"] == "running":
            raise SafeError("Another scan is running.")
        JOB.clear()
        CANCEL.clear()
        update(status="running", stage="Connecting", rows=0, total=0, done=0, table="")
        threading.Thread(
            target=worker, args=(config, policy, mode), daemon=True
        ).start()


def validate_config(config):
    if not isinstance(config, dict) or set(config) - {
        "engine",
        "label",
        "host",
        "port",
        "database",
        "user",
        "secret",
        "file",
    }:
        raise SafeError("Unexpected connection parameter.")
    if config.get("engine") == "Demo":
        if config != DEMO:
            raise SafeError("Use the built-in sample connection.")
    else:
        label = config.get("label", "")
        if (
            not isinstance(label, str)
            or label == LABEL
            or not label.strip()
            or len(label) > 80
        ):
            raise SafeError(
                "Use a distinct, non-personal source label (1–80 characters)."
            )
        if config["engine"] not in ENGINES:
            raise SafeError("Unknown database engine.")
    return config["label"]


def worker(config, policy, mode):
    try:
        source = validate_config(config)
        parse_policy(policy, source)
        now = datetime.now(timezone.utc)
        sample = config["engine"] == "Demo"
        with demo(now) if sample else connect(config) as db:
            r = scan(
                db,
                source,
                "SQLite" if sample else config["engine"],
                policy,
                mode,
                update,
                CANCEL.is_set,
                now,
            )
        if CANCEL.is_set():
            raise SafeError("Scan cancelled. Partial results were discarded.")
        r["demo"] = sample
        with LOCK:
            before = next(
                (
                    old
                    for old in REPORTS
                    if SOURCES[old["id"]][0] == config
                    and old["mode"] == mode
                    and old["policy_hash"] == r["policy_hash"]
                    and old["coverage"] == r["coverage"] == "Full"
                ),
                None,
            )
            if before:

                def keys(report):
                    return {
                        (f["table"], f["column"], f["category"], f["primary"])
                        for f in report["findings"]
                        if f["status"] != "Passed"
                    }

                r["delta"] = {
                    "new": len(keys(r) - keys(before)),
                    "absent": len(keys(before) - keys(r)),
                    "previous": before["id"],
                }
            REPORTS.insert(0, r)
            SOURCES[r["id"]] = (config, policy)
            if len(REPORTS) > 20:
                old = REPORTS.pop()["id"]
                SOURCES.pop(old, None)
                DECISIONS.pop(old, None)
            update(status="complete", report=r["id"])
    except Exception as e:
        update(status="error", error=public_error(e))


def api(action, data):
    if action == "meta":
        return dict(
            engines=ENGINES,
            ports=PORTS,
            categories=list(HINTS),
            rules=RULES,
            example=example(),
            empty=EMPTY,
            demo=DEMO,
        )
    if action == "state":
        with LOCK:
            return {
                "job": JOB.copy(),
                "history": [
                    {
                        **{
                            k: r[k]
                            for k in (
                                "id",
                                "time",
                                "source",
                                "engine",
                                "mode",
                                "version",
                                "coverage",
                                "rows",
                                "demo",
                            )
                        },
                        "count": len(r["findings"]),
                        "fix": sum(f["status"] == "To fix" for f in r["findings"]),
                    }
                    for r in REPORTS
                ],
            }
    if action == "cancel":
        with LOCK:
            if JOB["status"] == "running":
                CANCEL.set()
        return {}
    if action == "test":
        c = data["config"]
        validate_config(c)
        with demo(datetime.now(timezone.utc)) if c == DEMO else connect(c) as db:
            n = len(db.catalog())
            if not n:
                raise SafeError("No visible base tables. Check reader access.")
            return {"tables": n}
    if action == "validate":
        p = data["policy"]
        parse_policy(p, data["source"])
        return {"hash": digest(p)}
    if action == "start":
        c = data["config"]
        parse_policy(data["policy"], validate_config(c))
        start(c, data["policy"], data["mode"])
        return {}
    with LOCK:
        rid = data.get("id")
        r = next((x for x in REPORTS if x["id"] == rid), None)
        if not r:
            raise SafeError("This scan is no longer in memory.")
        config, p = SOURCES[rid]
        if action == "report":
            return {"report": r, "policy": p, "tasks": DECISIONS.get(rid, {}).copy()}
        if action == "rescan":
            new = data.get("policy", p)
            parse_policy(new, config["label"])
            start(config, new, r["mode"])
            return {}
        if action == "task":
            i = data["index"]
            if (
                type(i) != int
                or not 0 <= i < len(r["findings"])
                or data["owner"] not in ["Privacy", "Security", "Data team", "Legal"]
                or data["state"] not in ["Open", "Investigating", "Ready to retest"]
            ):
                raise SafeError("Invalid review action.")
            work = DECISIONS.setdefault(rid, {})
            history = work.setdefault(str(i), [])
            history.append(
                dict(
                    time=datetime.now(timezone.utc).isoformat(),
                    state=data["state"],
                    owner=data["owner"],
                )
            )
            return history.copy()
    raise SafeError("Unknown operation.")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def allowed(self):
        host = f"127.0.0.1:{self.server.server_port}"
        return (
            self.headers.get("Host") == host
            and self.headers.get("Origin", "http://" + host) == "http://" + host
        )

    def respond(self, body, mime="application/json; charset=utf-8", code=200):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=True).encode()
        self.send_response(code)
        for k, v in {
            "Content-Type": mime,
            "Content-Length": str(len(body)),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'self'; connect-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'",
        }.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self.allowed():
            return self.respond({}, code=403)
        route = {
            "/": ("index.html", "text/html"),
            "/app.js": ("app.js", "text/javascript"),
            "/style.css": ("style.css", "text/css"),
        }
        if self.path not in route:
            return self.respond({}, code=404)
        name, mime = route[self.path]
        raw = (ROOT / "ui" / name).read_bytes()
        if self.path == "/":
            raw = raw.replace(b"__TOKEN__", TOKEN.encode())
        self.respond(raw, mime + "; charset=utf-8")

    def do_POST(self):
        if (
            not self.allowed()
            or not secrets.compare_digest(
                self.headers.get("X-Scope", "").encode(), TOKEN.encode()
            )
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.respond({}, code=403)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 4_000_000:
                raise SafeError("Request must be below 4 MB.")
            data = json.loads(self.rfile.read(n))
            result = api(self.path.removeprefix("/api/"), data)
        except Exception as e:
            return self.respond({"error": public_error(e)}, code=400)
        self.respond(result)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--no-demo", action="store_true")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        if not args.no_demo:
            start(DEMO, example(), "Full")
        url = f"http://127.0.0.1:{server.server_port}"
        print("Scope is running at", url, flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
