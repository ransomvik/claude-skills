# ecobee-skill

A command-line tool for reading and modifying an Ecobee thermostat via the Ecobee cloud
API. Designed as an AI agent skill — check sensor readings and comfort profiles, analyze
temperature spread, pull multi-day runtime and humidity reports, and apply raw setting
changes.

Tested with an **ecobee3 lite** plus remote SmartSensors. Works with any thermostat on the
account.

## Features

- Current status: per-sensor temperature/occupancy, active comfort profile, setpoints, and
  fan/circulation settings
- Analysis: sensors excluded from the active profile, temperature spread across the home,
  and all key settings in one view
- 9-day performance report (`perf9d`) — outdoor vs. indoor temps, cooling runtime, and
  drift above setpoint, for diagnosing "the AC can't keep up" during heat waves
- Humidity deep-dive — indoor RH vs. cooling and fan-only runtime, with optional
  before/after comparison around a settings change
- Apply arbitrary setting or comfort-profile changes as raw JSON
- Zero config: targets your account's registered thermostat automatically

## Requirements

- Python 3.8+ (standard library only — no pip install needed)
- An Ecobee account with at least one registered thermostat
- A browser session to capture a short-lived API token (see below)

## Install

```bash
git clone https://github.com/ransomvik/claude-skills.git
cd claude-skills/ecobee-skill
```

No dependencies to install — the scripts use only the Python standard library.

## Authentication

Ecobee's classic API accepts the token from an active browser session. Tokens last about
an hour; grab a fresh one when a command reports the token expired.

1. Open **ecobee.com** in your browser and sign in.
2. Open DevTools (**F12**) → **Console**, and paste `scripts/capture.js` (or the one-liner
   in [SKILL.md](SKILL.md)).
3. Click the **SENSORS** tile or the temperature dial so the page makes a request.
4. Copy the printed `Bearer eyJ…` token.
5. Cache it:
   ```bash
   printf '%s' '<eyJ… JWT>' > ~/.cache/ecobee-skill/token.txt
   ```
   Or pass it to any command with `--token`.

### Multiple thermostats

By default the skill targets your account's single registered thermostat. If you have more
than one, set the identifier:

```bash
cp .env.example .env
# set ECOBEE_THERMOSTAT_ID in .env, then export it, or:
export ECOBEE_THERMOSTAT_ID=123456789012
```

## Usage

All commands are run from the `ecobee-skill` directory.

### status
```bash
python3 scripts/ecobee.py status
```
Current sensor readings, the active comfort profile, setpoints, and fan/circulation
settings.

### analyze
```bash
python3 scripts/ecobee.py analyze
```
Sensors excluded from the active profile, temperature spread across the home, and all key
settings — the fastest way to explain a temperature swing.

### perf9d
```bash
python3 scripts/perf9d.py
```
Nine-day runtime report: per-day outdoor/indoor avg/max, cool setpoint, cooling hours, and
how far indoor temps drifted above setpoint. Great for "can the AC keep up?" questions.

### humidity_report
```bash
python3 scripts/humidity_report.py --days=12 --change=2026-07-05
```
Per-day indoor RH against outdoor conditions, cooling runtime, and fan-only runtime.
`--change=YYYY-MM-DD` marks a settings-change day and prints a before/after indoor-RH
average.

### apply
```bash
python3 scripts/ecobee.py apply --changes '{"settings":{"fanMinOnTime":15}}'
```
Applies a raw `thermostat` JSON object. When updating `program.climates`, include ALL
climates or the API rejects the request — run `status` first to read the full state.

## How it works

The scripts call the classic Ecobee REST API (`api.ecobee.com/1`) using a bearer token
lifted from an authenticated browser session. Reads use `selectionType: registered`;
`runtimeReport` needs an explicit thermostat id, which the scripts discover automatically
from the account. No account passwords are stored — only the short-lived token, cached in
`~/.cache/ecobee-skill/token.txt`.

## Use as an AI skill

Add `SKILL.md` to your agent's context and it will know which commands to run.

**Claude Code** — add to your `CLAUDE.md`:

```markdown
# Ecobee Skill
@/path/to/ecobee-skill/SKILL.md
All commands must be run from `/path/to/ecobee-skill`.
```

## License

MIT
