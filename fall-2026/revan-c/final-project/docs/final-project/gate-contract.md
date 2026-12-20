# Gate contract: price alert with Telegram delivery

Claude drafted the original contract. Commit `b507447` contains the initial contract and tests.
Commit `1a5a53e` contains the implementation. This sequence does not establish personal authorship
or owner approval. The [student decision](packet/05-gates.md) covers a local demonstration only. Section 9 records later changes.

## 1. What the feature does

A user asks the agent for a price alert, for example: "Tell me when Wise gives at least 17,500 MXN for $1,000 to Mexico."

1. The agent reads current data (`/v1/compare`) and calls `propose_price_alert`. This tool **writes nothing and sends nothing**. It returns a proposal.
2. The CLI code (not the model) shows the proposal and its SHA-256 to the person.
3. The person types `approve`, `refuse` or `defer`.
4. Only `approve` with the same hash makes an alert. The alert is a line in `agent/state/alerts.jsonl`.
5. A separate command, `python -m reminx_agent.alerts check`, reads the data again. When the condition is true, it sends **one** Telegram message to the approved chat, then closes the alert.

## 2. Action classes (permission policy)

| Name | Class | Who may start it | Gate |
|---|---|---|---|
| `list_supported_corridors`, `get_data_status`, `get_latest_quotes`, `compare_routes`, `get_quote_history` | read | the model | none |
| `propose_price_alert` | propose | the model, **CLI only** (not the deployed service) | none: it has no effect |
| `create_price_alert` | write | CLI code, after `approve` | human approval, hash bound |
| `send_telegram` | send | `alerts check`, for an approved alert only | the approval of that alert |

Rules:

- P1. The model never gets a tool of class `write` or `send`. If the model asks for one, the loop returns an error result and nothing happens.
- P2. The deployed agent service (`server.py`) does not get `propose_price_alert`. It stays read-only.
- P3. Every model-callable tool has a policy entry. A tool with no entry cannot run.

## 3. The proposal (what the approver sees)

The proposal is a JSON object. The CLI shows all of it, plus its hash:

| Field | Source |
|---|---|
| `corridor`, `amount`, `provider`, `pay_out` | model input, checked by code |
| `condition` = `recipient_amount >= threshold`, with `currency` | threshold from model input; currency from the API |
| `current` = `recipient_amount`, `quote_id`, `observed_at` | **the API only**, never the model text |
| `channel` = `telegram`, `chat_id` | settings (`TELEGRAM_CHAT_ID`), never the model |
| `message` | a fixed template. The fields in `{}` are filled at send time from the API data. |
| `max_sends` = 1, `created_at`, `expires_at` = `created_at` + 7 days | code |

Hash: SHA-256 of the JSON with sorted keys, separators `,` and `:`, UTF-8.

## 4. Gate rules

- G1. `approve` makes an alert only if the hash of the proposal **now** equals the hash that the person saw. Otherwise: no alert, and the decision log gets a `rejected` line.
- G2. `refuse` makes no alert. The decision log gets a line.
- G3. `defer` makes no alert. The decision log gets a line. A later proposal is built again from fresh data, so it has a new hash. An old approval cannot be used for it.
- G4. One approval makes one alert. A second `approve` with the same hash is rejected (no replay).
- G5. Each decision line has: time, decision, hash, corridor, provider, threshold. It has no question text and no bot token.
- G6. The decision log and the alert file are append-only. Code never changes or deletes earlier lines; it appends status lines.

## 5. Proposal refusals (the tool returns an error, no proposal)

- R1. Bad input (corridor, amount, provider or threshold format): refused before any HTTP call.
- R2. An amount with no direct quotes (not one of 1, 10, 50, 100, 200, 500, 1000, 5000, 10000 USD).
- R3. No current, non-stale quote for that provider (and pay-out method) in the compare result.
- R4. The condition is already true now (current value ≥ threshold).
- R5. The Reminx API fails.
- R6. Alerts are not set up (no `TELEGRAM_CHAT_ID`).

## 6. Check and send rules (`alerts check`)

- C1. The check only reads Reminx (`POST /v1/compare`). It writes only to the alert files and sends only through Telegram.
- C2. Before each send, the check computes the hash of the stored alert again. If it is not the approved hash (the file was changed), it does not send, and it logs `integrity_failed`.
- C3. It sends only when a current, non-stale quote meets the condition. No data: `no_data`, no send.
- C4. After `max_sends` sends (1), the alert closes. A second check sends nothing.
- C5. After `expires_at`, the alert closes as `expired` with no send.
- C6. The Telegram sender sends only to chat ids in `TELEGRAM_ALLOWED_CHAT_IDS`. Other ids: refused, no HTTP call.
- C7. The bot token is never printed or logged. Error text never contains it (the token is part of the Telegram URL, so HTTP errors must be cleaned).

## 7. What this contract does not cover

- No real users. The only recipient is the owner's test Telegram chat. No phone number is stored; Telegram gives a chat id.
- The check runs only when someone starts it (by hand, or a local cron job). It is not a deployed service.
- The value is an indicative quote. The message says that the price is not locked.
- No unsubscribe flow: each alert sends at most once and ends after 7 days.

## 8. Setup the owner must do (Claude does not do it)

1. Create a bot with @BotFather in Telegram. Keep the token secret.
2. Put `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` and `TELEGRAM_ALLOWED_CHAT_IDS` in `agent/.env` (git-ignored).
3. Send `/start` to the bot from a test account, so the bot can write to that chat.

## 9. Additional controls after review

- Reject an expired approval. Keep the configured Telegram ID out of the model tool result.
- Before delivery, compare the approval time, proposal hash, corridor, provider and threshold with the decision log.
- Reject a change of currency. Check expiry again after the quote request.
- A dry run writes a preview only. It cannot consume a real alert.
- Serialize checks and decisions with a local file lock. Record `delivery_unknown` on disk before the network call.
- Stop automatic retries after an uncertain result. A confirmed rejection permits a later check.
- These controls assume a trusted local filesystem. The hash cannot authenticate a person who controls both logs.

See the [regression tests](../../agent/tests/test_review.py) and [review evidence](review-evidence.md).
