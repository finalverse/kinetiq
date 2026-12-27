from http.client import HTTPConnection
import json
from threading import Thread
from urllib.parse import urlsplit

import pytest

from kinetiq import lab, profile
from kinetiq.state import digest
from kinetiq.world import vendor


def test_studio_access():
    app, url = lab.server(b"test", None)
    location = urlsplit(url)
    auth = {"Origin": "http://"+location.netloc, "Content-Type": "application/json",
            "X-Studio": location.fragment.removeprefix("local=")}
    with app:
        worker = Thread(target=app.serve_forever, args=(.02,), daemon=True)
        worker.start()
        try:
            def request(method, path, headers=None, payload="{}"):
                client = HTTPConnection(location.hostname, location.port, timeout=2)
                try:
                    client.request(method, path, body=payload, headers=headers or {})
                    res = client.getresponse()
                    res.read()
                    return res.status
                finally:
                    client.close()

            assert request("GET", "/") == 404
            assert request("GET", location.path) == 200
            assert request("POST", "/plan") == 403
            for field in ("Origin", "Host", "X-Studio", "Content-Type"):
                assert request("POST", "/plan", auth | {field: "invalid"}) == 403
            assert request("POST", "/plan", auth, "x"*4097) == 413
            assert request("POST", "/plan", auth) == 422
            assert request("POST", "/path", auth) == 422
        finally:
            app.shutdown()
            worker.join()


def test_rehearsal_keeps_python_number_encoding(monkeypatch):
    monkeypatch.setattr(lab, "rehearse", lambda *_: {"profile": profile(wave=1)})
    result = lab.operation(None, "/check", {"profile": profile()})
    assert digest(json.loads(result["document"])) == result["approval"]


def test_reject_substituted_script(tmp_path):
    (tmp_path/"three.min.js").write_text("bad")
    with pytest.raises(ValueError):
        vendor(tmp_path)
