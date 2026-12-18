"""Small, opt-in checks for a mobile handoff. Python 3.9+, standard library."""
import argparse
import http.client
import os
import re
import shutil
import socket
import subprocess
import sys
import time

HOST = "127.0.0.1"
LIMIT = 256 * 1024
TIMEOUT = 3


def capture(argv, timeout):
    """Keep tool diagnostics, private paths and raw status out of the report."""
    try:
        result = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=timeout, check=False)
        return result.stdout.decode("utf-8", "replace") if result.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def tmux_target():
    pane = os.environ.get("TMUX_PANE", "")
    if not os.environ.get("TMUX") or not re.fullmatch(r"%[0-9]+", pane):
        return "unconfirmed"
    result = capture(["tmux", "display-message", "-p", "-t", pane,
                      "#{session_id} #{pane_id} #{pane_dead}"], 2).strip()
    match = re.fullmatch(r"(\$[0-9]+) " + re.escape(pane) + " 0", result)
    return f"session={match[1]} pane={pane}" if match else "unconfirmed"


def hook_summary(text):
    """Accept only known labels and bounded values, ignoring every other line."""
    fields = (("paired", "yes|no"), ("notifications", "on|off"),
              ("paired_devices", "[0-9]{1,6}"), ("event_delivery", "enabled|paused|disabled"))
    parts = []
    for key, values in fields:
        suffix = r"(?: \([0-9]{1,6} enabled\))?" if key == "event_delivery" else ""
        m = re.search(r"^" + key + r":[ \t]*(" + values + ")" + suffix + r"[ \t]*$",
                      text, re.MULTILINE)
        parts.append(f"{key}={m[1] if m else 'unknown'}")
    # Report only supported display names from the agent section, never paths.
    agents = ("Claude Code", "Codex", "OpenCode", "Antigravity CLI", "Pi", "Cursor CLI",
              "DeepSeek Harness", "Grok Build", "Kimi Code", "Oh My Pi")
    section = text.partition("\nagent hooks:\n")[2]
    for agent in agents:
        match = re.search(r"^  " + re.escape(agent) + r":[ \t]+"
                          r"(installed \(agent config missing\)|installed|detected, not installed|not detected)"
                          r" \([^\n]*\)$", section, re.MULTILINE)
        if match:
            parts.append(f"{agent}={match[1]}")
    return " ".join(parts)


def host(args):
    commands = ("ssh", "mosh-server", "tmux", "herdr", "rex", "tailscale", "redock-hook")
    present = [cmd for cmd in commands if shutil.which(cmd)]
    print("on PATH:", ", ".join(present) or "none")
    print("SSH environment:", "present" if os.environ.get("SSH_CONNECTION") else "unknown")
    hint = (os.environ.get("REDOCK_TERM_PROGRAM", "").strip().lower() == "redock"
            or bool(os.environ.get("REDOCK_RUNTIME_ID", "").strip()))
    print("Redock environment hint:", "present" if hint else "unknown")
    print("tmux:", tmux_target() if "tmux" in present else "unconfirmed")
    if args.hook_status:
        status = capture(["redock-hook", "status"], 7) if "redock-hook" in present else ""
        print("hook:", hook_summary(status))
        if not re.search(r"^paired:[ \t]*(yes|no)[ \t]*$", status, re.MULTILINE):
            return 2
    return 0


def port_number(value):
    if not re.fullmatch(r"[0-9]{1,5}", value) or not 1 <= int(value) <= 65535:
        raise argparse.ArgumentTypeError("expected a port from 1 to 65535")
    return int(value)


def route(value):
    if (len(value) > 512 or not re.fullmatch(r"/[a-zA-Z0-9_./~-]*", value)
            or "//" in value or ".." in value.split("/")):
        raise argparse.ArgumentTypeError("use a simple local route without query or fragment")
    return value


def probe(port):
    # Never send HTTP to an unknown listener just to find out if a port is in use.
    try:
        with socket.create_connection((HOST, port), timeout=TIMEOUT):
            print(f"busy: {port} accepts TCP connections. Leave its listener alone.")
            return 1
    except ConnectionRefusedError:
        print(f"no listener observed: {port}. Bind strictly and verify after startup.")
        return 0
    except OSError:
        print("unknown: TCP check failed")
        return 2


def request(port, path, needle):
    # A literal loopback host, no proxies, credentials, cookies, redirects or retries.
    conn = http.client.HTTPConnection(HOST, port, timeout=TIMEOUT)
    deadline = time.monotonic() + TIMEOUT
    try:
        conn.request("GET", path, headers={"Accept-Encoding": "identity"})
        with conn.getresponse() as response:
            if response.status != 200:
                print(f"unverified: HTTP {response.status}. No redirect followed.")
                return 1
            if response.getheader("Content-Encoding", "identity").lower() != "identity":
                print("unverified: encoded response. Use a plain project-specific route.")
                return 1
            body = bytearray()
            while len(body) < LIMIT:
                if time.monotonic() > deadline:
                    raise TimeoutError
                block = response.read1(min(16384, LIMIT - len(body)))
                if not block:
                    break
                body.extend(block)
                if needle in body:
                    print("host match: HTTP 200 + expected marker")
                    print(f"http://{HOST}:{port}{path}")
                    print("phone path: untested")
                    return 0
            print("unverified: HTTP 200 but no marker in the first 256 KiB")
            return 1
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    inventory = modes.add_parser("host", help="list tools and check the current tmux pane")
    inventory.add_argument("--hook-status", action="store_true",
                           help="run redock-hook status (can contact your configured relay)")
    for name in ("probe", "preview"):
        command = modes.add_parser(name, help="check one loopback port")
        command.add_argument("port", type=port_number)
    command.add_argument("--path", type=route, default="/")
    command.add_argument("--expect", required=True, help="distinctive, public UTF-8 text in the response")
    args = parser.parse_args()
    if args.mode == "host":
        return host(args)
    if args.mode == "probe":
        return probe(args.port)
    if len(args.expect.strip()) < 5 or len(args.expect) > 256:
        parser.error("use a distinctive public marker of at least 5 characters")
    try:
        return request(args.port, args.path, args.expect.encode())
    except ConnectionRefusedError:
        print("unknown: connection refused. Check the port and network namespace.")
    except (OSError, http.client.HTTPException, ValueError):
        print("unknown: request failed or timed out. Check the server locally.")
    return 2


if __name__ == "__main__":
    sys.exit(main())
