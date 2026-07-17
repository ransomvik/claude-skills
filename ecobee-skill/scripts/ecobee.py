#!/usr/bin/env python3
"""Ecobee thermostat skill — read and modify settings via the Ecobee cloud API.

Token comes from a browser session: load ecobee.com, paste scripts/capture.js in the
console, click the thermostat, then copy the printed token. Pass it with --token or let
it read from ~/.cache/ecobee-skill/token.txt (auto-saved on first use).
"""

import sys
import json
import argparse
import urllib.request
import urllib.parse
import urllib.error
import datetime
import os
import base64

# Optional: only needed for `apply` on multi-thermostat accounts. When unset, commands
# target the account's registered thermostat automatically.
THERMOSTAT_ID = os.environ.get("ECOBEE_THERMOSTAT_ID", "")
TOKEN_CACHE = os.path.expanduser("~/.cache/ecobee-skill/token.txt")
BASE_URL = "https://api.ecobee.com/1"


# ── Token helpers ─────────────────────────────────────────────────────────────

def load_token(token_arg=None):
    if token_arg:
        _save_token(token_arg)
        return token_arg
    if os.path.exists(TOKEN_CACHE):
        return open(TOKEN_CACHE).read().strip()
    print("No token found. Get one:\n  1. Open ecobee.com in your browser\n  2. Paste scripts/capture.js in the browser console\n  3. Click the thermostat\n  4. Copy the printed token\n  5. Re-run with --token <token>")
    sys.exit(1)

def _save_token(token):
    os.makedirs(os.path.dirname(TOKEN_CACHE), exist_ok=True)
    with open(TOKEN_CACHE, "w") as f:
        f.write(token)

def check_token(token):
    payload = token.split(".")[1]
    padded = payload + "=" * (4 - len(payload) % 4)
    data = json.loads(base64.b64decode(padded))
    exp = datetime.datetime.fromtimestamp(data["exp"])
    remaining = (exp - datetime.datetime.now()).total_seconds()
    if remaining < 0:
        print(f"Token expired {-remaining/60:.0f} min ago. Get a fresh one from ecobee.com.")
        sys.exit(1)
    if remaining < 300:
        print(f"Warning: token expires in {remaining/60:.0f} min.")
    return remaining


# ── API helpers ───────────────────────────────────────────────────────────────

def _headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Origin": "https://www.ecobee.com",
        "Referer": "https://www.ecobee.com/",
    }

def api_get(token, selection):
    body = json.dumps({"selection": selection})
    url = f"{BASE_URL}/thermostat?format=json&body={urllib.parse.quote(body)}"
    req = urllib.request.Request(url, headers=_headers(token))
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())

def api_post(token, body):
    data = json.dumps(body).encode()
    req = urllib.request.Request(f"{BASE_URL}/thermostat?format=json", data=data,
                                 headers=_headers(token), method="POST")
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())

def get_thermostat(token):
    result = api_get(token, {
        "selectionType": "registered",
        "selectionMatch": "",
        "includeSettings": True,
        "includeRuntime": True,
        "includeSensors": True,
        "includeProgram": True,
    })
    return result["thermostatList"][0]


# ── Commands ──────────────────────────────────────────────────────────────────

def cmd_status(args):
    token = load_token(args.token)
    check_token(token)
    t = get_thermostat(token)

    runtime  = t["runtime"]
    settings = t["settings"]
    program  = t["program"]
    sensors  = t["remoteSensors"]
    cur_ref  = program["currentClimateRef"]
    active   = next((c for c in program["climates"] if c["climateRef"] == cur_ref), None)
    active_ids = {x["id"].rsplit(":", 1)[0] for x in (active or {}).get("sensors", [])}

    print(f"\n=== {t['name']}  —  {t['thermostatTime']} ===")
    print(f"Mode: {settings['hvacMode']}   Profile: {cur_ref}")
    print(f"Target: heat {runtime['desiredHeat']/10:.1f}°F  /  cool {runtime['desiredCool']/10:.1f}°F\n")

    print("SENSORS:")
    for s in sorted(sensors, key=lambda x: -int(next((c['value'] for c in x['capability'] if c['type']=='temperature'), '0'))):
        temp = next((c["value"] for c in s["capability"] if c["type"] == "temperature"), None)
        occ  = next((c["value"] for c in s["capability"] if c["type"] == "occupancy"), None)
        in_p = "✓" if s["id"] in active_ids else "✗"
        occ_str = f"  occupied" if occ == "true" else ""
        print(f"  [{in_p}] {s['name']:<16} {int(temp)/10:.1f}°F{occ_str}" if temp else f"  [{in_p}] {s['name']}")

    print("\nCOMFORT PROFILES:")
    for c in program["climates"]:
        marker = " ◄" if c["climateRef"] == cur_ref else "  "
        names  = ", ".join(x["name"] for x in c.get("sensors", []))
        print(f"{marker} {c['name']:<12}  heat={c['heatTemp']/10:.0f}°F  cool={c['coolTemp']/10:.0f}°F  [{names}]")

    print(f"\nSmart Circulation: {settings.get('smartCirculation')}   "
          f"Fan min: {settings.get('fanMinOnTime')} min/hr   "
          f"Follow Me: {settings.get('followMeComfort')}")


def cmd_analyze(args):
    token = load_token(args.token)
    check_token(token)
    t = get_thermostat(token)

    sensors  = t["remoteSensors"]
    program  = t["program"]
    settings = t["settings"]
    cur_ref  = program["currentClimateRef"]
    active   = next((c for c in program["climates"] if c["climateRef"] == cur_ref), None)
    active_ids = {x["id"].rsplit(":", 1)[0] for x in (active or {}).get("sensors", [])}

    print("\n=== ECOBEE ANALYSIS ===\n")

    # Sensor temps and exclusions
    temps = []
    excluded_occupied = []
    for s in sensors:
        temp = next((c["value"] for c in s["capability"] if c["type"] == "temperature"), None)
        occ  = next((c["value"] for c in s["capability"] if c["type"] == "occupancy"), "false")
        if temp:
            temps.append((s["name"], int(temp)/10))
        if s["id"] not in active_ids and temp:
            excluded_occupied.append((s["name"], int(temp)/10, occ == "true"))

    if excluded_occupied:
        print("⚠  SENSORS EXCLUDED FROM ACTIVE PROFILE:")
        for name, temp, occ in excluded_occupied:
            print(f"   {name}: {temp:.1f}°F{'  (OCCUPIED)' if occ else ''}")
        print()

    if temps:
        temps.sort(key=lambda x: x[1])
        spread = temps[-1][1] - temps[0][1]
        print(f"Temp spread: {spread:.1f}°F  ({temps[0][0]} {temps[0][1]:.1f}°F → {temps[-1][0]} {temps[-1][1]:.1f}°F)")

    print("\nSETTINGS:")
    flags = {
        "smartCirculation": ("Smart Circulation", False),
        "fanMinOnTime":     ("Fan min on time",   0),
        "followMeComfort":  ("Follow Me",         False),
        "heatCoolMinDelta": ("Heat/cool delta",   None),
        "autoAway":         ("Auto Away",         False),
    }
    for key, (label, default) in flags.items():
        val = settings.get(key, default)
        if key == "heatCoolMinDelta" and val is not None:
            val = f"{val/10:.1f}°F"
        elif key == "fanMinOnTime":
            val = f"{val} min/hr"
        print(f"   {label:<20} {val}")

    print("\nPROFILE SENSOR COVERAGE:")
    for c in program["climates"]:
        names = [x["name"] for x in c.get("sensors", [])]
        print(f"   {c['name']:<12}  {', '.join(names)}")


def cmd_apply(args):
    token = load_token(args.token)
    check_token(token)

    changes = json.loads(args.changes)
    selection = ({"selectionType": "thermostats", "selectionMatch": THERMOSTAT_ID}
                 if THERMOSTAT_ID else
                 {"selectionType": "registered", "selectionMatch": ""})
    body = {"selection": selection, "thermostat": changes}

    print("Applying changes...")
    result = api_post(token, body)
    status = result.get("status", {})
    if status.get("code") == 0:
        print("✓ Done")
    else:
        print(f"✗ Error {status.get('code')}: {status.get('message')}")


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ecobee thermostat control")
    parser.add_argument("--token", help="Bearer token (saved automatically on first use)")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("status",  help="Current sensor readings and comfort profiles")
    sub.add_parser("analyze", help="Full analysis with recommendations")

    ap = sub.add_parser("apply", help="Apply raw JSON changes to the thermostat")
    ap.add_argument("--changes", required=True,
                    help='JSON thermostat object, e.g. \'{"settings":{"fanMinOnTime":15}}\'')

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    {"status": cmd_status, "analyze": cmd_analyze, "apply": cmd_apply}[args.command](args)
