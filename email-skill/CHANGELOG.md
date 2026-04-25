# Changelog

All notable changes to `email-skill` are documented here.

## [1.1.0] — 2026-04-25

### Added
- `empty-trash` command — permanently expunges all messages in the Trash folder via IMAP EXPUNGE. Accepts `--mailbox` to target any folder. Irreversible. Useful for reclaiming storage quota on servers (like ProtonMail) where deleted messages in Trash still count against usage.

## [1.0.0] — 2026-04-01

### Added
- `check` — list recent messages from any mailbox with `--limit`, `--recent`, and `--unseen` filters
- `fetch` — retrieve a full message by UID including body text, HTML, and attachment metadata
- `download` — save message attachments to disk; supports `--file` to grab a single attachment by name
- `search` — filter messages by sender, subject, date range, and read status
- `mark-read` / `mark-unread` — set or clear the `\Seen` flag on one or more messages by UID
- `add-flag` / `remove-flag` — set or clear arbitrary IMAP flags; supports friendly names (`seen`, `flagged`, `answered`, `deleted`, `draft`) and custom keyword flags
- `get-flags` — retrieve all flags currently set on a message
- `move` — move one or more messages between mailboxes
- `draft` — compose and save a draft to the Drafts folder; supports HTML body and file-based subject/body inputs
- `list-mailboxes` — enumerate all folders/mailboxes on the account
- `send` — send plain text or HTML email via SMTP with attachment support, CC/BCC, and multiple recipients; gated behind `SMTP_ALLOW_SEND=true`
- `test` — verify the SMTP connection and send a test message to yourself
- Interactive `setup.sh` — prompts for server details, writes `.env`, and tests both IMAP and SMTP connections
- `.env.example` with annotated defaults for ProtonMail Bridge and Gmail
