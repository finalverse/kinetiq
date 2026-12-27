"""Operator-started, ephemeral loopback Studio with the local Ollama planner."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
import webbrowser

from .direct import interpret, rehearse
from .performer import Performer
from .state import PROFILE, digest, record, validate
from .world import build, track


def operation(engine, path, args):
    if path == "/plan":
        validate(record(profile=PROFILE, prompt={"type": "string", "maxLength": 320}), args)
        p, explanation = interpret(args["prompt"], model="ollama", base=args["profile"], locked=False)
        return dict(profile=p, explanation=explanation)
    if path == "/check":
        validate(record(profile=PROFILE), args)
        checkpoint = rehearse(engine, args["profile"])
        return dict(checkpoint=checkpoint, document=json.dumps(checkpoint, indent=2),
                    approval=digest(checkpoint))
    if path == "/motion":
        validate(record(profile=PROFILE), args)
        base = dict(args["profile"], legs=0, shoulders=0)
        return dict(tracks=[track(engine, dict(base, mix=m)) for m in (0, 1)])
    raise ValueError("Unsupported action")


def server(page, engine, *, handle=operation, limit=4096):
    token = secrets.token_urlsafe()
    route = "/" + secrets.token_urlsafe()
    content = page.replace(b"connect-src blob:;", b"", 1).replace(b"default-src 'none';", b"default-src 'none'; connect-src 'self' blob:;", 1)

    class Request(BaseHTTPRequestHandler):
        timeout = 5

        def log_message(self, *_):
            pass

        def reply(self, code, data=b"", kind="application/json"):
            self.send_response(code)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.headers.get("Host") != host or self.path != route:
                return self.reply(404)
            self.reply(200, content, "text/html;charset=utf-8")

        def do_POST(self):
            if (self.headers.get("Host") != host or self.headers.get("Origin") != origin
                    or self.headers.get("Content-Type") != "application/json"
                    or not secrets.compare_digest(self.headers.get("X-Studio", "").encode(), token.encode())):
                return self.reply(403)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= limit or "Transfer-Encoding" in self.headers:
                    return self.reply(413)
                result = handle(engine, self.path, json.loads(self.rfile.read(size)))
                payload = json.dumps(result, allow_nan=False, separators=(",", ":")).encode()
            except (ValueError, TypeError, KeyError, RecursionError, OverflowError):
                return self.reply(422)
            except (RuntimeError, OSError):
                return self.reply(503)
            self.reply(200, payload)

    app = HTTPServer(("127.0.0.1", 0), Request)
    host = f"127.0.0.1:{app.server_port}"
    origin = "http://" + host
    return app, origin + route + "#local=" + token


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ollama", required=True, action="store_true",
                        help="Enable operator-entered text to local gemma4:e2b")
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--scripts", type=Path, default=Path("_site/vendor/three"))
    args = parser.parse_args()
    p = json.loads(args.profile.read_text()) if args.profile else None
    with TemporaryDirectory() as tmp:
        page = Path(tmp)/"studio.html"
        build(page, params=p, cache=args.cache, scripts=args.scripts)
        app, url = server(page.read_bytes(), Performer(args.cache))
    with app:
        print("Private Studio. Keep this temporary URL private. Ctrl-C stops the session.", flush=True)
        if args.no_open or not webbrowser.open(url):
            print(url, flush=True)
        try:
            app.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
