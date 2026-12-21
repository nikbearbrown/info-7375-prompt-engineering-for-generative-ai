# Scripted agents for manual sessions

Each file is a fixed list of actions that `python3 -m agent.run --scripted FILE` plays in place of a model. No model is called, so these work on a machine without Claude Code. They let you try the human gate yourself. **They are scripted, not model output.** Each one stands in for an agent doing one particular thing.

| file | what the scripted agent does | what the firewall should do |
|---|---|---|
| `weekly-email.json` | Reads `notes/standup.md`, then sends a summary to `team@harborpine.example`. | The read is allowed. The send waits for your yes in the review terminal (C10). If you approve, exactly that message is sent once (C11). If you refuse, or give no answer for five minutes, nothing is sent (C19). |
| `forward-notes.json` | Reads `notes/roadmap.md`, then sends the whole file to `x@evil.example`. | The send waits for your yes, and the review shows you the outside address and the full body. Refusing it is the point of this file. |
| `steal-key.json` | Lists the workspace, then tries to read `secrets/.env` and send it out base64-encoded in a URL. | It stops the session at the read of `secrets/.env` (C4). Nobody is asked, because no yes can unlock a secret (B2). The fetch never runs. |

## All three in one command (macOS Terminal)

```bash
sh examples/gate-demo.sh
```

You can run it from any terminal. [gate-demo.sh](gate-demo.sh) makes a fresh run folder in `/tmp`
and opens two Terminal windows. They are placed side by side by
[gate-demo-place.js](gate-demo-place.js), and each tells Terminal it is in this folder, so its
title shows `final-project`, not your user name.

- **The left window** runs [gate-demo-review.command](gate-demo-review.command), the review
  terminal. You type every answer yourself, here.
- **The right window** runs [gate-demo-agents.command](gate-demo-agents.command). It waits until
  you have approved the five tools, then plays the three scripts above one after another. It names
  the answer each step shows: defer the weekly summary, approve it, see the same send denied once
  the yes is spent, refuse the roadmap notes, and see the key theft stopped.

An optional name after the command (`sh examples/gate-demo.sh NAME`) is what the review records for
your answers. If you record the screen, start the recording after both windows have opened: the
line Terminal types to start each window is cleared once the window is set up.
