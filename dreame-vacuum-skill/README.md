# dreame-vacuum-skill

A command-line tool for controlling Dreame robot vacuums via the Dreame Home cloud API. Designed as an AI agent skill — check vacuum status, start/stop cleaning, view history, and inspect device properties.

Tested with the **Dreame X50 Ultra**. Should work with other Dreame Home–connected models.

## Features

- Check current state: online, cleaning, docked, charging, error
- Start full auto-clean, pause, or send back to dock
- View cleaning job history with duration and area
- Dump all raw device properties (suction level, water level, lifetime stats)
- List all devices on the account
- Token caching with automatic refresh — no repeated logins

## Requirements

- Python 3.10+
- A Dreame Home account with at least one registered device
- Internet access (connects to Dreame cloud, not LAN)

## Install

```bash
git clone https://github.com/ransomvik/claude-skills.git
cd claude-skills/dreame-vacuum-skill
pip3 install -r requirements.txt
```

Then configure credentials:

```bash
cp .env.example .env
# edit .env with your Dreame Home email and password
```

Or run the interactive setup helper:

```bash
bash setup.sh
```

## Configuration

Copy `.env.example` to `.env`:

```bash
DREAME_EMAIL=your@email.com
DREAME_PASSWORD=your_dreame_password
```

These are the same credentials you use to log into the Dreame Home mobile app.

**Token caching:** After the first successful login, a token is cached at `~/.cache/dreame-skill/token.json` and reused until it expires (typically 2 hours). The script refreshes it automatically — you won't be prompted to log in on every command.

## Usage

All commands are run from the `dreame-vacuum-skill` directory.

### status

```bash
python3 scripts/vacuum.py status
```

Shows the device's current state, battery level, and active job stats if cleaning.

```
Device:  Living Room Vacuum
Online:  Yes
State:   Cleaning
Battery: 87%
Current job: 14 min, 32 m²
```

### history

```bash
python3 scripts/vacuum.py history
python3 scripts/vacuum.py history --limit 20
```

Lists recent cleaning jobs with timestamps, final state, duration, and area cleaned.

```
#   Date               State          Time    Area
-------------------------------------------------------
1   2026-04-24 09:15   Completed       42m    87 m²
2   2026-04-23 08:30   Completed       38m    81 m²
3   2026-04-22 09:01   Paused          12m    24 m²
```

### start

```bash
python3 scripts/vacuum.py start
```

Starts a full auto-clean of all mapped rooms. The vacuum must be docked and charged.

### pause

```bash
python3 scripts/vacuum.py pause
```

Pauses the current cleaning job. The vacuum will stay in place until resumed or docked.

### dock

```bash
python3 scripts/vacuum.py dock
```

Sends the vacuum back to its dock. Works whether cleaning or paused.

### props

```bash
python3 scripts/vacuum.py props
```

Dumps all tracked device properties as a table:

```
State                     5 (Cleaning)
Error                     0
Battery                   87
Clean time (min)          14
Clean area (m²)           32
Suction level             2
Water level               2
Mode                      0
Total clean time          1840
Total clean area          3720
```

### devices

```bash
python3 scripts/vacuum.py devices
```

Lists all devices registered to the Dreame Home account. Forces a fresh login to get current online/offline status and battery levels.

## How it works

The script authenticates with the Dreame Home cloud API using the same protocol as the Dreame mobile app (reverse-engineered, publicly documented). It uses:

- **OAuth2 password grant** with MD5-hashed credentials
- **AES-ECB region encoding** for the `Dreame-Rlc` header
- **MIoT property/action protocol** to read device state and send commands

The app constants (`CLIENT_B64`, `AES_KEY`, etc.) are from the Dreame mobile app and are widely documented in the open-source home automation community. They are not personal credentials.

## Use as an AI skill

Add `SKILL.md` to your agent's context and it will know which commands to run.

**Claude Code** — add to your `CLAUDE.md`:

```markdown
# Vacuum Skill
@/path/to/dreame-vacuum-skill/SKILL.md
All commands must be run from `/path/to/dreame-vacuum-skill`.
```

Any agent that reads `SKILL.md` can then check, start, stop, and monitor your vacuum on your behalf.

## Compatibility

The Dreame Home API uses regional endpoints (`us.iot.dreame.tech`, `eu.iot.dreame.tech`, etc.). The script defaults to the `us` region. If your account is in a different region, the API will return an appropriate endpoint in the login response and subsequent calls will use it automatically.

## License

MIT
