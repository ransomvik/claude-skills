# Life Skill

Personal life tracker for **Derek** — tasks, appointments, and pet health — backed by an Obsidian vault synced via iCloud to iPhone.

All commands must be run from `/Users/ransomvik/dev/claude-skills/life-skill`.

Vault: `/Users/ransomvik/Library/Mobile Documents/iCloud~md~obsidian/Documents/ransomvik/Life/`

## Mobile capture

Drop quick notes into the **`Life/Inbox/`** folder in Obsidian on iPhone. They sync automatically and show up in `inbox` and `morning` output. Favorite the Inbox folder in Obsidian mobile for one-tap access.

## Commands

### task — add a task
```bash
python3 scripts/life.py task --title "Schedule eye exam" --due 2026-05-15 --priority high
```
`--due` and `--priority` are optional.

### appt — add an appointment
```bash
python3 scripts/life.py appt --title "Dentist" --date 2026-06-01 --time 10:00 --location "Downtown Dental"
```
`--time`, `--location`, and `--notes` are optional.

### pet — add a pet health entry
```bash
python3 scripts/life.py pet --pet "Rusty" --item "Heartworm pill" --due 2026-06-01
```
`--due` and `--notes` are optional.

### list — list all pending items
```bash
python3 scripts/life.py list [--type task|appointment|pet]
```
Shows all pending items sorted by due date, with overdue/today/countdown tags.

### due — show items due soon
```bash
python3 scripts/life.py due [--days 14]
```
Default: next 7 days. Shows overdue separately.

### done — mark an item complete
```bash
python3 scripts/life.py done "dentist"
```
Matches on partial filename or title.

### inbox — show mobile Inbox notes
```bash
python3 scripts/life.py inbox
```
Lists unprocessed notes dropped into Obsidian Inbox from iPhone.

### morning — daily digest
```bash
python3 scripts/life.py morning
```
Prints a summary of overdue, today, this week, and this month. Includes inbox count.

To send as email:
```bash
python3 scripts/morning_email.py
```

## Scheduling the morning email

Set up a daily 8am email using the schedule skill or a cron:
```
0 8 * * * cd /Users/ransomvik/dev/claude-skills/life-skill && python3 scripts/morning_email.py
```
