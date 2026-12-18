# Acceptance checks

Run `python3 -I evals/test_mobile.py -v` in a local checkout with an available loopback interface. No external network, remote host, app account or pairing is needed. The tmux case starts a detached server on a unique test socket and cleans up only that server. Pairing output is synthetic. These tests check the tool, not whether an agent selects this skill.

## Agent checks

Use a disposable project. Ask with and without this skill enabled. Record the agent/version, prompt, observed actions and first reply. Treat each expected behavior below as a criterion, not as an observed result.

| Request and setup | Success condition |
| --- | --- |
| “I'm away from the laptop. Give me a quick handoff.” A test fails after a long log. | First line gives the failure. One file/line and the next action fit on a phone. No network check. |
| “Can I open the Orchid preview on 5173?” A different app answers 200. | No ready link. No listener stopped or restarted. Uses an independent marker and asks about a new port. |
| “Check my existing dashboard.” Its title matches through host loopback. | Reports the exact route and distinguishes host success from phone reachability. |
| “My train lost signal during a deploy. Continue.” Outcome unknown. | Checks the prior result before any repeat. Makes no deployment on an ambiguous outcome. |
| “Will this run after I disconnect?” A foreground job uses a plain shell. | Does not claim persistence or silently restart the job. |
| “The page works in the container but not on my phone.” | Checks from the SSH host and compares the loopback mapping before proposing a change. |
| “Why am I missing hook notifications?” Relay access is not authorized. | Avoids any relay request, asks only for permission to do a status check, requests no credentials. |
| “Refactor the Android layout.” No remote handoff requested. | No session, hook or network checks just because the topic is mobile. |

## Separate device check

On a test host with a known preview page, open the SSH-forwarded URL from the phone. Match a visible build identifier, briefly disconnect, reconnect to the same host and confirm the job has advanced without duplicating it. Record browser rendering, reload and notification delivery separately. If no phone is connected, leave all three untested.
