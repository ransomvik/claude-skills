# Changelog

All notable changes to `dreame-vacuum-skill` are documented here.

## [1.0.0] — 2026-04-25

### Added
- `status` — report online state, current activity (cleaning/docked/charging/error), battery percentage, and active job stats
- `history` — list recent cleaning jobs with timestamp, final state, duration (minutes), and area cleaned (m²); accepts `--limit`
- `start` — send the start full auto-clean action via Dreame cloud API
- `pause` — pause the current cleaning job
- `dock` — send the vacuum back to its dock
- `props` — dump all tracked device properties (state, error code, battery, suction level, water level, mode, total lifetime area and time)
- `devices` — list all devices registered to the Dreame Home account with online status and battery level; forces a fresh token
- OAuth2 login with MD5-hashed credentials and AES-ECB region encoding matching the Dreame mobile app protocol
- Token caching at `~/.cache/dreame-skill/token.json` with automatic refresh on expiry
- Human-readable state labels for all known Dreame device state codes
- `.env.example` with annotated credential fields
- `requirements.txt` for `requests`, `pycryptodome`, `python-dotenv`
- Interactive `setup.sh` for guided credential configuration and connection test
