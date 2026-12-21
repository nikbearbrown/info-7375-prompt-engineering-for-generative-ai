# Chrome Web Store listing

Everything the Chrome Web Store dashboard asks for, in the order it asks. Each answer matches
[proxa-extension/manifest.json](../../proxa-extension/manifest.json) and the
[privacy policy](https://proxafor.me/privacy.html); if either changes, change this page with it.

## Build the upload

```
node scripts/package-extension.mjs
```

This writes `dist/proxa-extension-<version>.zip`. The store copy of the manifest has no `key` (the store
signs the item itself) and no `http://localhost:8080` page, so a store install trusts only proxafor.me.

## Store listing tab

| Field | Value |
|---|---|
| Name | Proxa |
| Summary | Fills job applications with your approved resume, using the model tools on your own computer. You always press Submit. |
| Category | Productivity (Workflow and planning) |
| Language | English (United States) |
| Screenshots | [screenshot-1.png](screenshot-1.png), [screenshot-2.png](screenshot-2.png), [screenshot-3.png](screenshot-3.png) (1280x800) |
| Small promo tile | [promo-small.png](promo-small.png) (440x280) |
| Homepage | https://proxafor.me |
| Support | https://github.com/Vrajesh-works/agent-proxa/issues |

The images come from real E2E screenshots, cropped so no test-account wording shows:
`PLAYWRIGHT_CORE=<path to playwright-core/index.mjs> node scripts/webstore-assets.mjs`.

### Description

```
Proxa writes a resume for each job using only what is in your own master resume, then helps you apply with it.

How it works
- Find jobs: search company career pages once, then filter by date, location, remote, experience and visa sponsorship.
- Write the resume: your own model writes a resume for the job. A truthfulness check makes sure every line comes from your master resume, with no new numbers, tools or skills.
- Apply: open the job's application form and click Fill in the Proxa side panel. Proxa fills the form with the resume you approved and your saved answers. You read it, and you press Submit. Proxa never submits for you.
- Track: every approved job moves to the Tracker, with the exact resume you sent.

Your model, your computer
Proxa has no server and no model of its own. It runs Claude Code or Codex CLI, already installed and signed in on your computer, through the small Proxa Connector, with every tool turned off. Your data stays in your browser.

Setup
1. Add this extension.
2. Download the Proxa Connector from proxafor.me (Profile, Models) and open it once.
3. Sign in at proxafor.me with Google.

Privacy policy: https://proxafor.me/privacy.html
```

## Privacy practices tab

### Single purpose

```
Proxa helps the user apply to jobs with a resume written from their own master resume: it fills application forms that the user opens, with the resume the user approved in the Proxa web app, and runs the user's own local model tool for that web app.
```

### Permission justifications

| Permission | Justification |
|---|---|
| storage | Keeps, on this computer only, the resume the user approved for autofill (for at most 24 hours), their form answers, search settings and model choice, so the side panel can fill a form and score a job page. |
| sidePanel | The Proxa side panel is the whole user interface: it shows the job on the current page, the approved resume, and the Fill and Draft answers buttons. |
| nativeMessaging | Talks to the Proxa Connector, a program the user installs on their own computer, which runs the user's own model tool (Claude Code or Codex CLI) for the Proxa web app, and starts that tool's own sign-in when the user clicks Sign in (the user signs in on Anthropic's or OpenAI's page; Proxa never sees the password). Proxa has no server. |
| scripting | Fills the application form on the current tab, or reads the job posting there, only when the user clicks Fill, Draft answers or Read this job. |
| Host permission (optional https://*/*) | Asked for one site at a time, only when the user clicks Fill or Read this job on that site, because job application forms live on many different company sites. The extension has no access to any site until the user grants it. |
| Content script on proxafor.me | Lets the Proxa web app at proxafor.me pass the approved resume to the extension and reach the user's local model through it. It runs on no other site. |

### Remote code

No, I am not using remote code. Every script is in the package.

### Data usage

Tick these, and only these:

- **Personally identifiable information**: the user's name and email (to show the signed-in account), and the contact details in the approved resume (to fill forms).
- **Website content**: the text of a job page or application form, read only when the user clicks Read this job, Fill or Draft answers.

Leave the rest unticked: health, financial, authentication information, personal communications, location,
web history and user activity are not collected. The approved resume and what was filled stay on the
user's computer; job text is sent only to the model tool the user installed and signed in to themselves.

Certify all three statements:

- I do not sell or transfer user data to third parties, outside of the approved use cases.
- I do not use or transfer user data for purposes that are unrelated to my item's single purpose.
- I do not use or transfer user data to determine creditworthiness or for lending purposes.

Privacy policy URL: `https://proxafor.me/privacy.html`

## Owner steps

1. Register at https://chrome.google.com/webstore/devconsole (one-time $5 fee) and verify the contact email.
2. New item: upload `dist/proxa-extension-<version>.zip`, then fill the two tabs above.
3. Copy the item id from the dashboard URL (32 letters a to p). It goes into `EXTENSION_IDS` in
   [proxa-connector/host.js](../../proxa-connector/host.js) and `store` in
   [proxa-connector/extension-id.json](../../proxa-connector/extension-id.json), then a new `connector-v*` tag
   releases a connector that trusts the store install; installed connectors pick it up with their next update (C17e).
4. Submit for review. Review usually takes a few days; native messaging and broad optional host access can make it longer.
5. Once the listing is public, set `EXTENSION_STORE_URL` in [proxa-web/js/config.js](../../proxa-web/js/config.js)
   (`https://chromewebstore.google.com/detail/<item id>`), which turns the setup step into an Add to Chrome button.
   Before that the link would open a page that does not exist yet.

Status: item `dkpfkjfckbebjflkdfmoidmlgdgbhpeg` submitted for review on 2026-12-21; connector 0.8.1 trusts it.
