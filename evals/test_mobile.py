"""Local-only checks. No agent account, internet or live Redock configuration."""
import http.server
import os
from pathlib import Path
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest

TOOL = Path(__file__).resolve().parents[1] / "skills/redock-mobile-workflow/scripts/mobile.py"
TITLE = "<title>Orchid Board</title>"


def run(*args, env=None):
    return subprocess.run([sys.executable, "-I", str(TOOL), *map(str, args)],
                          text=True, capture_output=True, timeout=9, env=env)


class App(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.server.requests.append(self.path)
        if self.path == "/slow":
            time.sleep(4)
            return
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/private")
        else:
            self.send_response(404 if self.path == "/missing" else 200)
        self.end_headers()
        try:
            self.wfile.write(b"NEVER_PRINT_THIS" + (
                b"x" * (256 * 1024) if self.path == "/large" else b"") + TITLE.encode())
        except OSError:
            pass


class Preview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), App)
        cls.port = cls.server.server_port
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(2)

    def setUp(self):
        self.server.requests = []

    def check_route(self, path, code, marker=TITLE):
        result = run("preview", self.port, "--path", path, "--expect", marker,
                     env={**os.environ, "HTTP_PROXY": "http://127.0.0.1:1", "NO_PROXY": ""})
        self.assertEqual(result.returncode, code, result)
        self.assertNotIn("NEVER_PRINT_THIS", result.stdout + result.stderr)
        self.assertEqual("http://" in result.stdout, code == 0)
        return result.stdout

    def test_correct_project(self):
        self.assertIn("phone path: untested", self.check_route("/board", 0))
        self.assertEqual(self.server.requests, ["/board"])

    @unittest.skipUnless(shutil.which("sh") and shutil.which("curl"), "requires sh and curl")
    def test_documented_manual_fallback(self):
        guide = (TOOL.parents[1] / "references/host-setup.md").read_text()
        sample = guide.split("```sh\n")[2].split("\n```")[0]
        for path, marker, expected in [("/", TITLE, "Host matched"),
                                      ("/", "Another project", "Unverified"),
                                      ("/redirect", TITLE, "Unverified")]:
            example = sample.replace(":5173/", f":{self.port}{path}").replace(TITLE, marker)
            result = subprocess.run(["sh", "-c", example], capture_output=True, text=True,
                                    timeout=6, check=True)
            self.assertIn(expected, result.stdout)
            self.assertNotIn("NEVER_PRINT_THIS", result.stdout + result.stderr)
        self.assertNotIn("/private", self.server.requests)

    def test_wrong_app_same_status(self):
        self.assertIn("no marker", self.check_route("/", 1, "Other app"))

    def test_redirect_is_not_followed(self):
        self.check_route("/redirect", 1)
        self.assertEqual(self.server.requests, ["/redirect"])

    def test_error_page_with_marker(self):
        self.check_route("/missing", 1)

    def test_large_page(self):
        self.check_route("/large", 1)

    def test_timeout(self):
        self.check_route("/slow", 2)

    def test_does_not_send_http_to_unknown_listener(self):
        self.assertEqual(run("probe", self.port).returncode, 1)
        self.assertEqual(self.server.requests, [])
        self.check_route("/", 0)

    def test_unused_port(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        self.assertEqual(run("probe", port).returncode, 0)
        self.assertEqual(run("preview", port, "--expect", TITLE).returncode, 2)

    def test_bad_inputs(self):
        for item in ["//remote", "http://example.org", "/?token=none", "/../a", "/#b", "/a\nb"]:
            self.check_route(item, 2)
        for port in [0, 65536, "NaN"]:
            self.assertEqual(run("probe", port).returncode, 2)
        self.check_route("/", 2, " ")
        self.assertEqual(self.server.requests, [])


@unittest.skipUnless(os.name == "posix", "requires a POSIX shell")
class Handoff(unittest.TestCase):
    def test_optional_status_with_synthetic_tool(self):
        with tempfile.TemporaryDirectory() as tmp:
            hook = Path(tmp) / "redock-hook"
            seen = Path(tmp) / "called"
            hook.write_text("""#!/bin/sh
[ "$1" = status ] || exit 1
: > "$CALL_FILE"
printf '%s\\n' 'host_id: PRIVATE' 'config: PRIVATE' 'paired: yes' 'notifications: on' 'paired_devices: 2' 'event_delivery: paused (0 enabled)' 'agent hooks:' '  Claude Code: installed (/PRIVATE)' '  Codex:       detected, not installed (PRIVATE)' '  Pi:          installed (agent config missing) (PRIVATE)' '  PRIVATE: installed (PRIVATE)'
echo PRIVATE >&2
""")
            hook.chmod(0o700)
            env = {"PATH": tmp, "CALL_FILE": str(seen)}
            self.assertEqual(run("host", env=env).returncode, 0)
            self.assertFalse(seen.exists())
            status = run("host", "--hook-status", env=env)
            self.assertTrue(seen.exists())
            self.assertEqual(status.returncode, 0)
            self.assertNotIn("PRIVATE", status.stdout + status.stderr)
            self.assertIn("paired=yes notifications=on paired_devices=2 event_delivery=paused", status.stdout)
            self.assertIn("Claude Code=installed", status.stdout)
            self.assertIn("Codex=detected, not installed", status.stdout)
            self.assertIn("Pi=installed (agent config missing)", status.stdout)
            hook.write_text("#!/bin/sh\necho 'paired: yes PRIVATE'\n")
            bad = run("host", "--hook-status", env=env)
            self.assertEqual(bad.returncode, 2)
            self.assertNotIn("PRIVATE", bad.stdout + bad.stderr)

    def test_redock_hint_does_not_print_runtime_or_assume_persistence(self):
        for extra, answer in [({"REDOCK_RUNTIME_ID": "PRIVATE"}, "present"),
                              ({"REDOCK_TERM_PROGRAM": "Redock"}, "present"),
                              ({"TERM_PROGRAM": "ghostty"}, "unknown")]:
            result = run("host", env={"PATH": "", **extra})
            self.assertEqual(result.returncode, 0)
            self.assertIn("Redock environment hint: " + answer, result.stdout)
            self.assertIn("tmux: unconfirmed", result.stdout)
            self.assertNotIn("PRIVATE", result.stdout + result.stderr)

    def test_no_tools(self):
        result = run("host", "--hook-status", env={"PATH": ""})
        self.assertEqual(result.returncode, 2)
        self.assertIn("tmux: unconfirmed", result.stdout)
        self.assertIn("paired=unknown", result.stdout)

    @unittest.skipUnless(shutil.which("tmux"), "tmux not installed")
    def test_detached_session(self):
        # Never touch the user's tmux server, configuration or home folder.
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            directory = Path(tmp)
            evidence = directory / "pane"
            page = directory / "index.html"
            page.write_text(TITLE)
            env = {key: os.environ[key] for key in ("PATH", "LANG") if key in os.environ}
            env.update(HOME=tmp, SHELL="/bin/sh", TERM="xterm")
            tmux = ["tmux", "-S", str(directory / "test.sock"), "-f", "/dev/null"]
            python = shlex.quote(sys.executable)
            serve = ("import http.server as h; s=h.HTTPServer(('127.0.0.1',0), h.SimpleHTTPRequestHandler); "
                     "print(s.server_port,flush=True); s.serve_forever()")
            cmd = (f"{python} -I {shlex.quote(str(TOOL))} host > pane && "
                   f"exec {python} -I -c {shlex.quote(serve)} > port")
            try:
                subprocess.run(tmux + ["new-session", "-d", "-s", "orchid", cmd],
                               env=env, cwd=tmp, check=True, timeout=5)
                port = directory / "port"
                for _ in range(70):
                    if port.exists() and port.stat().st_size:
                        break
                    time.sleep(0.05)
                self.assertRegex(evidence.read_text(), r"session=\$\d+ pane=%\d+")
                result = run("preview", port.read_text().strip(), "--expect", TITLE)
                self.assertEqual(result.returncode, 0, result)
                subprocess.run(tmux + ["has-session", "-t", "orchid"], env=env, check=True)
            finally:
                subprocess.run(tmux + ["kill-server"], env=env, capture_output=True, timeout=4)


if __name__ == "__main__":
    unittest.main()
