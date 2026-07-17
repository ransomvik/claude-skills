---
name: ecobee
description: Read and modify an Ecobee thermostat via the Ecobee cloud API. Check current sensor readings and comfort profiles, run a full analysis of temperature spread and settings, pull multi-day runtime/performance and humidity reports, and apply raw setting changes.
---

All commands must be run from the `ecobee-skill` directory.

Token is captured from an active browser session and cached at
`~/.cache/ecobee-skill/token.txt` (expires ~1 hour after capture). Commands target the
account's registered thermostat automatically; set `ECOBEE_THERMOSTAT_ID` only if your
account has more than one thermostat.

## Getting a Token

Tokens come from an active browser session (they can't be generated from the CLI) and
last about an hour.

1. Open **ecobee.com** in your browser, sign in.
2. Open DevTools (**F12**) → **Console** tab → clear it.
3. Paste this single line, press Enter (it returns `undefined` — that's correct):
   ```js
   (()=>{const f=window.fetch;window.fetch=function(){const o=arguments[1];if(o&&o.headers){const a=o.headers.Authorization||o.headers.authorization;if(a)console.log('TOKEN',a);}return f.apply(this,arguments);};})()
   ```
4. Click the **SENSORS** tile or the temperature dial — anything that fetches data.
5. It prints `TOKEN Bearer eyJ…`. Copy the whole `Bearer eyJ…` string.
6. Cache it: `printf '%s' '<eyJ… JWT>' > ~/.cache/ecobee-skill/token.txt` (scripts also
   take `--token`, and strip a leading `Bearer `).

`scripts/capture.js` is the fuller version and also exposes `go(body)` to POST changes
directly from the browser if a CLI write returns code 14 (token accepted for reads but
rejected for writes).

**Tip:** paste the snippet as ONE line. A newline pasted mid-code raises a
`SyntaxError: string literal contains an unescaped line break`.

## Commands

### status
```bash
python3 scripts/ecobee.py status [--token TOKEN]
```
Shows current sensor readings, which sensors are active in the current profile, comfort
profile setpoints, and smart circulation / fan min time / follow me.

### analyze
```bash
python3 scripts/ecobee.py analyze [--token TOKEN]
```
Full analysis: sensors excluded from the active profile, temperature spread across all
sensors, and all key settings. Use this to diagnose temperature-swing issues.

### perf9d (9-day performance / heat-wave check)
```bash
python3 scripts/perf9d.py [TOKEN]
```
9-day runtime report: per-day outdoor + indoor avg/max, cool setpoint, cooling hours, and
drift above setpoint (did it keep up?), plus total runtime, min/max range limits, and
comfort profiles. Uses the `runtimeReport` API — the best tool for diagnosing "AC can't
keep up" / capacity questions during hot stretches.

### humidity_report
```bash
python3 scripts/humidity_report.py [--days=12] [--change=YYYY-MM-DD] [TOKEN]
```
Per-day indoor RH vs. outdoor conditions, cooling runtime, and fan-only runtime. Pass
`--change=YYYY-MM-DD` to mark a settings-change day and print a before/after indoor-RH
average (handy for A/B-testing a `fanMinOnTime` or dehumidify change).

### apply
```bash
python3 scripts/ecobee.py apply --changes 'JSON' [--token TOKEN]
```
Apply raw JSON changes to the thermostat. The JSON is the `thermostat` object — only
include the fields you want to change.

Examples:
```bash
# Change a setting
python3 scripts/ecobee.py apply --changes '{"settings":{"fanMinOnTime":20}}'

# Update a comfort profile's setpoints
python3 scripts/ecobee.py apply --changes '{"program":{"climates":[{"climateRef":"home","heatTemp":700,"coolTemp":730}]}}'
```

**Note:** When updating `program.climates`, you must include ALL climates (away, sleep,
home, and any custom profiles) or the API returns a validation error. Run `status` first
to read the full current state.

## Browser Fallback (when CLI POST fails)

If the API returns code 14 (expired) for POSTs from the CLI despite a valid token, use the
browser to send changes directly — the browser session auth bypasses the issue. Load
`scripts/capture.js` and use the `go(body)` function:

```javascript
go({
  selection: {selectionType: 'registered', selectionMatch: ''},
  thermostat: {settings: {fanMinOnTime: 20}}
})
```
