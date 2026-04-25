# email-skill

A command-line IMAP/SMTP email tool designed as an AI agent skill. Works with any standard email server — Gmail, Fastmail, Outlook, ProtonMail Bridge, self-hosted, and others.

All commands output JSON, making them easy for AI agents to parse and act on.

## Features

- **Read** — check inbox, fetch full messages, search by sender/subject/date/flags
- **Organize** — mark read/unread, flag messages, move between folders, empty trash
- **Write** — save drafts to your Drafts folder
- **Send** — send plain text or HTML email with attachments and CC/BCC (opt-in)
- **Attachments** — download attachments from any message to disk

## Requirements

- Node.js 18+
- An IMAP/SMTP email account

## Install

```bash
git clone https://github.com/ransomvik/claude-skills.git
cd claude-skills/email-skill
npm install
```

Then configure credentials:

```bash
cp .env.example .env
# edit .env with your server details
```

Or run the interactive setup helper:

```bash
bash setup.sh
```

## Configuration

Copy `.env.example` to `.env` and fill in your values:

```bash
# IMAP
IMAP_HOST=127.0.0.1       # ProtonMail Bridge default
IMAP_PORT=1143             # ProtonMail Bridge default
IMAP_USER=your@email.com
IMAP_PASS=your_bridge_token
IMAP_TLS=false
IMAP_REJECT_UNAUTHORIZED=false
IMAP_MAILBOX=INBOX

# SMTP
SMTP_HOST=127.0.0.1
SMTP_PORT=1025
SMTP_SECURE=false
SMTP_USER=your@email.com
SMTP_PASS=your_bridge_token
SMTP_FROM=your@email.com
SMTP_REJECT_UNAUTHORIZED=false
SMTP_ALLOW_SEND=false      # set to true to enable send
```

### ProtonMail Bridge settings

ProtonMail Bridge runs locally and presents a standard IMAP/SMTP interface. Use these settings:

| Setting | Value |
|---|---|
| IMAP host | `127.0.0.1` |
| IMAP port | `1143` |
| SMTP host | `127.0.0.1` |
| SMTP port | `1025` |
| TLS | `false` (Bridge handles encryption) |
| Reject unauthorized | `false` (self-signed cert) |
| Password | Bridge-generated token (not your Proton password) |

The Bridge token is shown in the ProtonMail Bridge app under your account.

### Gmail settings

| Setting | Value |
|---|---|
| IMAP host | `imap.gmail.com` |
| IMAP port | `993` |
| SMTP host | `smtp.gmail.com` |
| SMTP port | `587` |
| TLS | `true` |
| Password | App password (not your Gmail password) |

Enable 2FA on your Google account, then generate an App Password at myaccount.google.com → Security → App passwords.

## Usage

All commands are run from the `email-skill` directory.

### Check inbox

```bash
node scripts/imap.js check
node scripts/imap.js check --limit 5
node scripts/imap.js check --recent 2h
node scripts/imap.js check --unseen
node scripts/imap.js check --mailbox Sent --limit 20
```

### Fetch a message

```bash
node scripts/imap.js fetch 1234
node scripts/imap.js fetch 1234 --mailbox Archive
```

Returns full message including headers, body text, HTML, and attachment metadata.

### Search

```bash
node scripts/imap.js search --from boss@example.com
node scripts/imap.js search --subject "invoice" --since 2025-01-01
node scripts/imap.js search --unseen --recent 7d
node scripts/imap.js search --from noreply@github.com --limit 50
```

### Download attachments

```bash
node scripts/imap.js download 1234
node scripts/imap.js download 1234 --dir ~/Downloads
node scripts/imap.js download 1234 --file report.pdf --dir ~/Downloads
```

### Mark messages

```bash
node scripts/imap.js mark-read 1234 1235 1236
node scripts/imap.js mark-unread 1234
```

### Flags

```bash
node scripts/imap.js add-flag 1234 --flag flagged
node scripts/imap.js remove-flag 1234 --flag flagged
node scripts/imap.js get-flags 1234

# Supported friendly names: seen, flagged, answered, deleted, draft
# Custom flags also work: $Junk, $NotJunk, etc.
```

### Move messages

```bash
node scripts/imap.js move 1234 --to Archive
node scripts/imap.js move 1234 1235 --to "Folders/financial"
node scripts/imap.js move 1234 --from Spam --to INBOX
```

### Empty trash

Permanently deletes all messages in Trash. **This is irreversible.**

```bash
node scripts/imap.js empty-trash
node scripts/imap.js empty-trash --mailbox "Deleted Items"
```

> **Note:** In most email clients, "deleting" a message moves it to Trash — it still counts against your storage quota. `empty-trash` issues an IMAP EXPUNGE which permanently removes the messages from the server. On ProtonMail, storage usage updates within a few minutes after expunge.

### Save a draft

```bash
node scripts/imap.js draft --to someone@example.com --subject "Hello" --body "Draft content"
node scripts/imap.js draft --subject "Newsletter" --html --body "<h1>Hello</h1>"
node scripts/imap.js draft --to team@example.com --subject "Update" --body-file message.txt
```

### List mailboxes

```bash
node scripts/imap.js list-mailboxes
```

### Send email

Sending is **disabled by default**. Set `SMTP_ALLOW_SEND=true` in `.env` to enable.

```bash
node scripts/smtp.js send --to recipient@example.com --subject "Hello" --body "World"
node scripts/smtp.js send --to recipient@example.com --subject "Report" --body "See attached" --attach report.pdf
node scripts/smtp.js send --to "a@b.com,c@d.com" --cc "e@f.com" --subject "Update" --html --body "<p>Hi team</p>"
node scripts/smtp.js test
```

## Use as an AI skill

This tool is designed to be used as a skill by AI coding agents. Add `SKILL.md` to your agent's context and it will know which commands to run.

**Claude Code** — add to your `CLAUDE.md`:

```markdown
# Email Skill
@/path/to/email-skill/SKILL.md
All commands must be run from `/path/to/email-skill`.
```

Any agent that reads `SKILL.md` can use this skill to check email, send messages, search, and organize on your behalf.

## License

MIT
