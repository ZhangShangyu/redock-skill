# Redock mobile workflow

Hand a coding task from a laptop to a phone without losing the session or opening the wrong app. This Agent Skill works with an existing SSH setup. The core checks require no app or account. Optional Redock agent notifications require Redock Pro and a paired host.

A common trap is that yesterday's server still owns port 5173. It returns HTTP 200. The agent says “ready” and you open the wrong build on your phone. This skill asks for one more piece of evidence: a marker from the project you actually asked to see.

## Try it

In a trusted project with a local preview, ask your coding agent:

> I'm switching to my phone. Check whether the tests are still running in this pane. Verify the existing dashboard on port 5173 using its title from the source. Leave other processes alone and give me a handoff.

An illustrative answer on a narrow screen:

```text
Tests running. Last result: 38 of 42 passed.
Rejoin: tmux session $2, pane %7.
Host matched the dashboard title on port 5173.
http://127.0.0.1:5173/
Open through SSH. Phone connection untested.
```

If the title differs, the agent should withhold the preview link, preserve the listener and ask whether to try another port. If the connection drops during a write, it should check the result before retrying.

## Install one skill

Read [the instructions](skills/redock-mobile-workflow/SKILL.md) and [the optional helper](skills/redock-mobile-workflow/scripts/mobile.py) first. Install with the Skills CLI in your project:

```sh
npx skills add ZhangShangyu/redock-skill --skill redock-mobile-workflow
```

Alternatively, copy the entire [redock-mobile-workflow](skills/redock-mobile-workflow) directory to the project location your agent reads:

| Agent | Project path |
| --- | --- |
| Claude Code | `.claude/skills/redock-mobile-workflow/` |
| Codex | `.agents/skills/redock-mobile-workflow/` |
| Antigravity | `.agents/skills/redock-mobile-workflow/` |

Check that the destination contains `SKILL.md` directly. Start a new session and ask for a phone handoff, or invoke the skill by name. If the agent doesn't discover project skills, provide the file as context. No automatic hook installation or changes to SSH configuration are involved.

## Run checks directly

From a clone of this repository, with Python 3.9+ and a trusted PATH:

```sh
cd skills/redock-mobile-workflow
python3 -I scripts/mobile.py host
python3 -I scripts/mobile.py probe 5173
```

`host` lists available tools and, when possible, the current tmux session and pane IDs. `probe` connects to one loopback port without sending HTTP. If a listener exists, confirm ownership before testing a known read-only route. Substitute a distinctive, non-secret marker from your own project:

```sh
python3 -I scripts/mobile.py preview 5173 --path / --expect '<title>Orchid Board</title>'
```

- Exit 0 means a matching preview, no observed listener for `probe`, or a completed inventory for `host`.
- Exit 1 means a mismatch, an unexpected status or an occupied port.
- Exit 2 means invalid input or an inconclusive check.

The helper uses the Python standard library. It checks IPv4 loopback only, skips redirects and proxies, and never prints response bodies. The marker must be in the first 256 KiB of uncompressed response data. An HTTP match cannot verify a phone connection, JS rendering or a particular commit unless the marker identifies it.

See [the recovery guide](skills/redock-mobile-workflow/references/host-setup.md) for manual checks without Python, container boundaries and live reload failures.

## Using Redock

For first connection, command discovery and missing alerts, use [the Redock checklist](skills/redock-mobile-workflow/references/redock.md). The host check recognizes a Redock environment hint without revealing its runtime ID. A hint can survive a reconnect or be missing inside an older pane. Always verify the job separately.

Open the URL using the saved host's SSH Web Preview in [Redock](https://redock.dev). Other clients can use an existing SSH local forward. A Mosh session alone does not forward HTTP.

If you already use Redock Hook and want a pairing check, `python3 -I scripts/mobile.py host --hook-status` runs the installed `redock-hook status`. This explicit option may contact your configured relay using its stored host credentials. The output is limited to pairing, notification mode, device count, delivery state and recognized agent installation states. No pairing changes or test messages are made. See the [agent setup guide](https://redock.dev/guide/agents).

## Verify a checkout

From the repository root, run `python3 -I evals/test_mobile.py -v`. It uses temporary loopback servers, a synthetic hook and, when available, a disposable tmux server with a private socket. See [manual acceptance cases](evals/README.md) for the separate agent and phone checks.

MIT. Maintained by the Redock project.
