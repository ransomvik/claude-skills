---
name: ytmusic
description: Manage a YouTube Music library — browse liked songs and playlists, search, add/remove tracks. Auth via Chrome browser cookies (no OAuth required).
---

Auth is derived automatically from Chrome's active YouTube session. No `.env` needed.

Auth cache: `~/.cache/ytmusic-skill/browser.json` — rebuilt on first run or when expired.

All commands must be run from the `ytmusic-skill` directory.

## Commands

### liked
```bash
python3 scripts/ytmusic.py liked [--limit 50]
```
Lists recently liked songs, newest first. E prefix = explicit.

### playlists
```bash
python3 scripts/ytmusic.py playlists
```
Lists all library playlists with track counts and IDs.

### playlist
```bash
python3 scripts/ytmusic.py playlist <name_or_id> [--limit 100]
```
Shows contents of a playlist. Name matching is case-insensitive and partial.

### search
```bash
python3 scripts/ytmusic.py search <query> [--limit 10]
```
Searches YouTube Music for songs.

### add
```bash
python3 scripts/ytmusic.py add <playlist> <query> [--explicit]
```
Searches for a song and adds the top result to a playlist. `--explicit` prefers the explicit version.

### remove
```bash
python3 scripts/ytmusic.py remove <playlist> <title>
```
Removes a song from a playlist by title (partial match).

### history
```bash
python3 scripts/ytmusic.py history [--limit 30]
```
Shows recent listening history.

### refresh
```bash
python3 scripts/ytmusic.py refresh
```
Force-rebuilds auth by re-exporting cookies from Chrome. Run this if commands start failing with auth errors.
