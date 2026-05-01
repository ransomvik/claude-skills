# claude-skills

AI agent skills for Claude Code and compatible tools. Each skill is a self-contained directory with a `SKILL.md` that tells the agent what commands are available, and scripts it can run to take action on your behalf.

## Skills

### [email-skill](./email-skill)

Read and send email via IMAP/SMTP. Works with any standard server — ProtonMail Bridge, Gmail, Fastmail, self-hosted, and others.

**Commands:** check, fetch, search, download attachments, mark read/unread, flag, move, empty-trash, draft, send, list-mailboxes

**Stack:** Node.js

```bash
cd email-skill && npm install && bash setup.sh
```

---

### [dreame-vacuum-skill](./dreame-vacuum-skill)

Control a Dreame robot vacuum via the Dreame Home cloud API.

**Commands:** status, history, start, pause, dock, props, devices

**Stack:** Python 3

```bash
cd dreame-vacuum-skill && pip3 install -r requirements.txt && bash setup.sh
```

---

### [ytmusic-skill](./ytmusic-skill)

Manage a YouTube Music library — browse liked songs and playlists, search, add/remove tracks. Auth is derived automatically from Chrome browser cookies; no API keys or OAuth setup required.

**Commands:** liked, playlists, playlist, search, add, remove, history, refresh

**Stack:** Python 3

```bash
cd ytmusic-skill && pip3 install -r requirements.txt && bash setup.sh
```

---

## Adding to Claude Code

Point Claude at a skill's `SKILL.md` from your `CLAUDE.md` file:

```markdown
# Email Skill
@/path/to/claude-skills/email-skill/SKILL.md
All commands must be run from `/path/to/claude-skills/email-skill`.

# Vacuum Skill
@/path/to/claude-skills/dreame-vacuum-skill/SKILL.md
All commands must be run from `/path/to/claude-skills/dreame-vacuum-skill`.

# YouTube Music Skill
@/path/to/claude-skills/ytmusic-skill/SKILL.md
All commands must be run from `/path/to/claude-skills/ytmusic-skill`.
```

Claude will read the skill docs and know which commands to run when you ask it to check your email, send a message, start the vacuum, etc.

## License

MIT
