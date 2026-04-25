---
name: dreame-vacuum
description: Control a Dreame robot vacuum via the Dreame Home cloud API. Check status, start/pause/dock the vacuum, view cleaning history, and dump raw device properties. Supports all Dreame Home account regions.
---

All commands must be run from the `dreame-vacuum-skill` directory.

Credentials are stored in `.env`. Token is cached at `~/.cache/dreame-skill/token.json` and auto-refreshes.

## Commands

### status
```bash
python3 scripts/vacuum.py status
```
Shows: online state, current activity, battery %, active error codes, current job stats.

### history
```bash
python3 scripts/vacuum.py history [--limit 10]
```
Lists recent cleaning jobs with date, state (Completed/Paused/Error), duration, and area.

### start
```bash
python3 scripts/vacuum.py start
```
Starts a full auto-clean of all rooms.

### pause
```bash
python3 scripts/vacuum.py pause
```
Pauses the current cleaning job.

### dock
```bash
python3 scripts/vacuum.py dock
```
Sends the vacuum back to its dock.

### props
```bash
python3 scripts/vacuum.py props
```
Dumps all key device properties: state, error, battery, suction, water level, mode, lifetime stats.

### devices
```bash
python3 scripts/vacuum.py devices
```
Lists all devices on the Dreame Home account (forces fresh login).
