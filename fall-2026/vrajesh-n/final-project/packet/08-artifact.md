# 08 Artifact

Drafted by Claude (Opus 5.5) on 2026-12-20; Vrajesh reviews it.

**The artifact is Proxa:** the web app (`proxa-web/`), the Chrome extension (`proxa-extension/`) and the local
connector (`proxa-connector/`), in this repository.

- How to run it from a fresh clone, with and without Claude: [README](../README.md#run-it-locally)
- Hosted copy (static, GitHub Pages): https://proxafor.me/ (repository: https://github.com/Vrajesh-works/agent-proxa). The old address https://vrajesh-works.github.io/agent-proxa/ redirects there; the extension never trusts that shared origin (S12 in the audit note)
- The demo video: `DEMO.md` (link, file name and SHA-256; the video file is not in git)

## Fresh-clone check

The commands a stranger runs, exactly as in the README:

```
git clone https://github.com/Vrajesh-works/agent-proxa.git
cd agent-proxa
npm test
npm run eval
npm run serve
```

Then http://localhost:8080/app/#/home?e2e=1 (local test mode: a synthetic user and the seeded Replay model), or sign in with Google. The record of a clean-clone run is in `STRANGER-RUN.md`.

## What a user gets

Updated 2026-12-21 for the five tabs (C12) and what followed. The earlier table described the app before C12.

| Where | What it does |
|---|---|
| Home | What needs the user next, and counts by stage |
| Jobs | One search of public boards, then filters that act at once: date, location, remote, experience, sponsorship, agency and defense (C14); each job ranked by skills shared with the master |
| Agent | A session per job: the model writes a resume from master facts only, C1 checks it, at most one repair, every step logged with the exact prompt and answer; a chat for follow-up questions |
| Job page | The resume, where each line came from, the job text; Approve, Refuse or Defer (G3); Download PDF and Apply with autofill only while the approval holds |
| Tracker | Each approved application's stage, moved only by the user (C9) |
| Profile | Master resume, the answers forms ask for, Models (default and backup, Sign in with Claude or ChatGPT, the connector download), Settings |
| Extension side panel | The job on the current tab, Autofill (Fill, Draft answers, never submits), the account and models from the app |
| Proxa Connector | `ProxaConnector.exe`: installs itself with one double-click, keeps itself up to date with signed releases (C15, C17) |
| Chrome Web Store | Item `dkpfkjfckbebjflkdfmoidmlgdgbhpeg`, submitted for review 2026-12-21; not yet public |
