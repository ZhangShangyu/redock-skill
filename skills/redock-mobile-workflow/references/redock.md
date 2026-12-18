# Redock connection and agent alerts

Choose the symptom below. A normal handoff needs only an existing connection and a way to find the work. Leave installation and notification settings alone unless the user specifically wants them changed.

## First connection or missing command

1. In Launch, select the saved SSH host and the account that owns the project. For a new host, verify its identity through a trusted channel before accepting its key. Do not ask for credentials in chat.
2. Confirm the checkout and a harmless command in that session. A Redock terminal can set `REDOCK_TERM_PROGRAM=redock` or `REDOCK_RUNTIME_ID`. Check only presence of the latter. Never print its value. Plain `TERM_PROGRAM` can describe the renderer. Markers can be inherited or missing, so they cannot establish who is connected.
3. If an agent starts interactively but a shortcut says “command not found”, compare the same command in both contexts, with the same account. In a POSIX shell, use e.g. `command -v codex >/dev/null && echo available || echo missing`. Run this through the existing noninteractive launcher only if authorized. Check the working directory and version manager before reinstalling anything. If only the shortcut fails, propose a verified executable path for that shortcut. Avoid changing login files or dumping the environment.
4. Use the existing tmux, Herdr or Rex session picker to resume work. For a fresh task needing persistence, choose a dedicated session in the project directory before starting the agent. For a dropped session, inspect its last result before starting another. Reopen Web Preview through SSH even when the interactive transport is Mosh.

## No alert after a job

A reachable shell, an installed hook, host pairing and delivered alerts are separate checks.

- **First setup only.** Redock agent integration requires Pro. In Profile → Agent Settings → Install & Pair, the user can select a saved host. This installs software and pairs the device. Run the agent and hook under the same user. On Windows, use SSH into the same WSL2 distribution. Keep pair codes private.
- **Existing setup.** First check Paired Hosts and Updates & Notifications in the app. If explicitly authorized to contact the configured relay, use the optional status check in [host checks](host-setup.md). Never paste the raw output. Report only the relevant agent and the blocking condition.
- **Paired but agent missing.** Check the named agent's detected and installed states. If it was installed later, suggest rerunning setup only after reviewing the change. In Codex, inspect `/hooks` for a pending trust decision. Never accept it on the user's behalf.
- **Paired but paused.** Check host notifications, device settings and system notification permissions before touching the integration. Unknown delivery policy can mean the relay was unreachable. Do not unpair to test it.
- **Everything enabled.** Ask whether a new, ordinary event arrived on the expected device. A status line alone cannot demonstrate delivery. Do not send a test notification without authorization.

Example reply for a synthetic result with an installed hook, a paired host and paused delivery:

```text
Codex hook installed. Host paired.
Event delivery paused. No settings changed.
Check Updates & Notifications on this device.
```

See [Redock Agent Setup](https://redock.dev/guide/agents) for current settings.
