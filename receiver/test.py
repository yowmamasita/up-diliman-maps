"""Runs the receiver locally with a stand-in for Discord. Needs Node. Never touches the live one."""

import http.server
import json
import os
import signal
import socket
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
posts, answer = [], [200]
# A free port, so two runs at once never answer for each other.
with socket.create_server(("127.0.0.1", 0)) as s:
    PORT = s.getsockname()[1]
JPEG = b"\xff\xd8\xff\xe0" + b"0" * 500


class Discord(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        posts.append(self.rfile.read(int(self.headers["Content-Length"])).decode("latin-1"))
        self.send_response(answer[0])
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *args):
        pass


def send(ip, *photos, origin="https://bensarmiento.com", **changes):
    log = {
        "id": str(uuid.uuid4()), "code": "UPD-01", "osm": "w1437019893", "title": "Test block",
        "kind": "found", "what": "Annex", "seen": "2026-12-26", "note": "", "nick": "sunny",
    } | changes  # fmt: skip
    edge = uuid.uuid4().hex
    body = b"".join(
        f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        for k, v in log.items()
    )
    for photo in photos:
        head = f'--{edge}\r\nContent-Disposition: form-data; name="photo"; filename="p.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'
        body += head.encode() + photo + b"\r\n"
    body += f"--{edge}--\r\n".encode()
    request = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/log", body,
        {"Origin": origin, "Content-Type": "multipart/form-data; boundary=" + edge, "CF-Connecting-IP": ip},
    )  # fmt: skip
    try:
        with urllib.request.urlopen(request, timeout=30) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def check():
    ok = {"saved": True, "alerted": True}
    assert send("1.1.1.1", JPEG, what="**Bold** @everyone [x](http://e.com)") == (200, ok)
    embed = json.loads(posts[-1].split("\r\n\r\n", 1)[1].split("\r\n--", 1)[0])
    assert embed["allowed_mentions"] == {"parse": []}
    assert "\\*\\*Bold" in embed["embeds"][0]["fields"][0]["value"]
    assert "photo-1.jpg" in posts[-1] and "photo-2.jpg" not in posts[-1]
    # Six photos at the size the page allows all arrive, each with its own content.
    assert send("1.1.1.3", *[JPEG + b"%d" % i * 1_400_000 for i in range(6)]) == (200, ok)
    for i in range(6):
        assert f'name="files[{i}]"; filename="photo-{i + 1}.jpg"' in posts[-1], i
        assert str(i) * 1_400_000 in posts[-1], i
    assert "6 sent" in posts[-1] and "attachment://photo-1.jpg" in posts[-1]
    # The same log sent four times at once, then again, posts once.
    same, before = str(uuid.uuid4()), len(posts)
    with ThreadPoolExecutor(4) as pool:
        got = list(pool.map(lambda _: send("1.1.1.2", JPEG, id=same), range(4)))
    # Those that overlap the first are told to wait, never that the alert failed.
    assert (200, ok) in got and all(g == (200, ok) or g[0] == 503 for g in got), got
    assert send("1.1.1.2", id=same) == (200, ok)
    assert len(posts) == before + 1
    # Bad input is refused and never posted.
    before = len(posts)
    for i, bad in enumerate([
        {"id": "x"}, {"code": "UPD-1"}, {"osm": "1"}, {"kind": "toString"}, {"seen": "today"},
        {"what": ""}, {"note": "n" * 501},
    ]):  # fmt: skip
        assert send(f"2.2.2.{i}", **bad)[0] == 400, bad
    assert send("2.2.2.20", b"<svg>")[0] == send("2.2.2.21", JPEG, b"<svg>")[0] == 400
    assert send("2.2.3.1", JPEG + b"0" * 3_100_000)[0] == 413
    assert send("2.2.3.3", *[JPEG] * 7)[0] == 413
    assert send("2.2.3.4", *[JPEG + b"0" * 1_800_000] * 6)[0] == 413
    assert send("2.2.3.2", origin="https://example.com")[0] == 403
    assert len(posts) == before
    # If Discord is down the log is kept, the sender is told, and a repeat doesn't post again.
    answer[0], lost = 500, str(uuid.uuid4())
    assert send("3.3.3.3", id=lost) == (200, {"saved": True, "alerted": False})
    answer[0] = 200
    before = len(posts)
    assert send("3.3.3.3", id=lost) == (200, {"saved": True, "alerted": False})
    assert len(posts) == before


if __name__ == "__main__":
    discord = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Discord)
    threading.Thread(target=discord.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as state, tempfile.TemporaryFile() as out:
        worker = subprocess.Popen(
            ["npx", "--yes", "wrangler@4.177.0", "dev", "--local", "--port", str(PORT), "--persist-to", state,
             "--var", f"DISCORD_WEBHOOK:http://127.0.0.1:{discord.server_port}/hook"],
            cwd=HERE, stdout=out, stderr=out, stdin=subprocess.DEVNULL, start_new_session=True,
        )  # fmt: skip
        try:
            for _ in range(80):
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{PORT}/", timeout=2)
                except urllib.error.HTTPError:
                    break
                except OSError:
                    time.sleep(0.5)
            check()
            print("Receiver keeps, dedupes, refuses and reports logs correctly.")
        except BaseException:
            out.seek(0)
            print(out.read().decode()[-3000:])
            raise
        finally:
            os.killpg(worker.pid, signal.SIGTERM)
            worker.wait()
