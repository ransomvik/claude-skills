#!/usr/bin/env python3
"""Dreame Home vacuum CLI — Rusty Bottoms X50 Ultra."""

import sys
import os
import json
import time
import hashlib
import base64
import argparse
from pathlib import Path
from datetime import datetime

try:
    import requests
    from Crypto.Cipher import AES
    from Crypto.Util.Padding import pad
    from dotenv import load_dotenv
except ImportError as e:
    print(f"Missing dependency: {e}")
    print("Run: pip3 install requests pycryptodome python-dotenv")
    sys.exit(1)

# Load .env from skill directory
_skill_dir = Path(__file__).parent.parent
load_dotenv(_skill_dir / ".env")

EMAIL = os.environ.get("DREAME_EMAIL", "")
PASSWORD = os.environ.get("DREAME_PASSWORD", "")
TOKEN_CACHE = Path.home() / ".cache" / "dreame-skill" / "token.json"

# App constants (reverse-engineered, public knowledge)
CLIENT_B64 = "ZHJlYW1lX2FwcHYxOkFQXmR2QHpAU1FZVnhOODg="
PASSWORD_SALT = "RAylYC%fmSKp7%Tq"
AES_KEY = b"EETjszu*XI5znHsI"

DEVICE_STATES = {
    1: "Idle", 2: "Paused", 3: "Error", 5: "Cleaning", 6: "Going home",
    8: "Charging", 9: "Charge complete", 10: "Sleeping", 12: "Docked",
    13: "Spot clean", 14: "Mapping", 15: "Cruising", 18: "Completed",
}

# ── Auth helpers ─────────────────────────────────────────────────────────────

def _md5_password(pw: str) -> str:
    return hashlib.md5((pw + PASSWORD_SALT).encode()).hexdigest()

def _make_rlc(region: str = "us", lang: str = "en", country: str = "US") -> str:
    plaintext = f"{region}|{lang}|{country}".encode()
    cipher = AES.new(AES_KEY, AES.MODE_ECB)
    return base64.b64encode(cipher.encrypt(pad(plaintext, AES.block_size))).decode()

def _login(region: str = "us") -> dict:
    url = f"https://{region}.iot.dreame.tech:13267/dreame-auth/oauth/token"
    headers = {
        "Authorization": f"Basic {CLIENT_B64}",
        "Tenant-Id": "000000",
        "User-Agent": "Dreame_Smarthome/2.1.9 (iPhone; iOS 18.4.1; Scale/3.00)",
        "Dreame-Meta": "cv=i_829",
        "Dreame-Rlc": _make_rlc(region),
        "Content-Type": "application/x-www-form-urlencoded",
    }
    data = {
        "grant_type": "password", "scope": "all", "platform": "IOS",
        "type": "account", "username": EMAIL, "password": _md5_password(PASSWORD),
    }
    r = requests.post(url, headers=headers, data=data, timeout=15)
    r.raise_for_status()
    return r.json()

def _load_token() -> dict | None:
    if TOKEN_CACHE.exists():
        t = json.loads(TOKEN_CACHE.read_text())
        expires_at = t.get("_expires_at", 0)
        if time.time() < expires_at - 60:
            return t
    return None

def _save_token(t: dict):
    t["_expires_at"] = time.time() + t.get("expires_in", 7200)
    TOKEN_CACHE.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_CACHE.write_text(json.dumps(t, indent=2))

def get_token(force_refresh: bool = False) -> dict:
    if not force_refresh:
        cached = _load_token()
        if cached:
            return cached
    token = _login("us")
    if "access_token" not in token:
        raise RuntimeError(f"Login failed: {token}")
    _save_token(token)
    return token

def _headers(token: dict) -> dict:
    region = token.get("region", "us")
    return {
        "Authorization": f"Basic {CLIENT_B64}",
        "Dreame-Auth": f"bearer {token['access_token']}",
        "Tenant-Id": token.get("tenant_id", "000000"),
        "User-Agent": "Dreame_Smarthome/2.1.9 (iPhone; iOS 18.4.1; Scale/3.00)",
        "Dreame-Meta": "cv=i_829",
        "Dreame-Rlc": _make_rlc(region),
        "Content-Type": "application/json",
    }

def _base_url(token: dict) -> str:
    return f"https://{token.get('region', 'us')}.iot.dreame.tech:13267"

# ── Device helpers ────────────────────────────────────────────────────────────

def get_device(token: dict) -> dict:
    url = f"{_base_url(token)}/dreame-user-iot/iotuserbind/device/listV2"
    r = requests.post(url, headers=_headers(token), json={}, timeout=15)
    r.raise_for_status()
    records = r.json().get("data", {}).get("page", {}).get("records", [])
    if not records:
        raise RuntimeError("No devices found on account")
    return records[0]

def _host_prefix(device: dict) -> str:
    bind_domain = device.get("bindDomain", "")
    return bind_domain.split(".")[0]

def get_props(token: dict, device: dict, props: list[tuple]) -> list:
    did = device["did"]
    prefix = _host_prefix(device)
    url = f"{_base_url(token)}/dreame-iot-com-{prefix}/device/sendCommand"
    body = {
        "did": did,
        "id": 1,
        "data": {
            "did": did, "id": 1,
            "method": "get_properties",
            "params": [{"siid": s, "piid": p, "did": did} for s, p in props],
        },
    }
    r = requests.post(url, headers=_headers(token), json=body, timeout=15)
    r.raise_for_status()
    result = r.json()
    return result.get("data", {}).get("result", [])

def send_action(token: dict, device: dict, siid: int, aiid: int, in_params: list = None) -> dict:
    did = device["did"]
    prefix = _host_prefix(device)
    url = f"{_base_url(token)}/dreame-iot-com-{prefix}/device/sendCommand"
    body = {
        "did": did,
        "id": 1,
        "data": {
            "did": did, "id": 1,
            "method": "action",
            "params": {"siid": siid, "aiid": aiid, "did": did, "in": in_params or []},
        },
    }
    r = requests.post(url, headers=_headers(token), json=body, timeout=15)
    r.raise_for_status()
    return r.json()

# ── Commands ──────────────────────────────────────────────────────────────────

def cmd_status(args):
    token = get_token()
    device = get_device(token)
    name = device.get("customName", device.get("model", device["did"]))
    online = device.get("online", False)

    results = get_props(token, device, [(2, 1), (2, 2), (3, 1), (4, 2), (4, 3)])
    by_key = {(r["siid"], r["piid"]): r.get("value") for r in results}

    state_code = by_key.get((2, 1), "?")
    state_label = DEVICE_STATES.get(state_code, f"Unknown ({state_code})")
    error = by_key.get((2, 2), 0)
    battery = by_key.get((3, 1), "?")
    clean_time = by_key.get((4, 2), 0)
    clean_area = by_key.get((4, 3), 0)

    print(f"Device:  {name}")
    print(f"Online:  {'Yes' if online else 'No'}")
    print(f"State:   {state_label}")
    print(f"Battery: {battery}%")
    if error:
        print(f"Error:   {error}")
    if clean_time:
        print(f"Current job: {clean_time} min, {clean_area} m²")

def cmd_history(args):
    token = get_token()
    device = get_device(token)
    limit = args.limit or 10

    url = f"{_base_url(token)}/dreame-user-iot/iotstatus/history"
    body = {
        "uid": token.get("uid", ""),
        "did": device["did"],
        "from": 0,
        "limit": limit,
        "siid": 4,
        "eiid": 1,
        "region": token.get("region", "us"),
        "type": 3,
    }
    r = requests.post(url, headers=_headers(token), json=body, timeout=15)
    r.raise_for_status()
    jobs = r.json().get("data", {}).get("list", [])

    if not jobs:
        print("No cleaning history found.")
        return

    print(f"{'#':<3} {'Date':<18} {'State':<14} {'Time':>6} {'Area':>7}")
    print("-" * 55)
    for i, job in enumerate(jobs, 1):
        try:
            props = {p["piid"]: p["value"] for p in json.loads(job.get("history", "[]"))}
            state = DEVICE_STATES.get(props.get(1), f"?({props.get(1)})")
            mins = props.get(2, 0)
            area = props.get(3, 0)
            ts = props.get(8, 0)
            date_str = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M") if ts else "?"
            print(f"{i:<3} {date_str:<18} {state:<14} {mins:>5}m {area:>6}m²")
        except Exception:
            print(f"{i:<3} (parse error)")

def cmd_start(args):
    token = get_token()
    device = get_device(token)
    result = send_action(token, device, siid=2, aiid=1)
    code = result.get("data", {}).get("result", {}).get("code", -1)
    print("Started cleaning." if code == 0 else f"Start command sent (code={code})")

def cmd_pause(args):
    token = get_token()
    device = get_device(token)
    result = send_action(token, device, siid=2, aiid=2)
    code = result.get("data", {}).get("result", {}).get("code", -1)
    print("Paused." if code == 0 else f"Pause command sent (code={code})")

def cmd_dock(args):
    token = get_token()
    device = get_device(token)
    result = send_action(token, device, siid=3, aiid=1)
    code = result.get("data", {}).get("result", {}).get("code", -1)
    print("Returning to dock." if code == 0 else f"Dock command sent (code={code})")

def cmd_props(args):
    token = get_token()
    device = get_device(token)
    all_props = [
        (2, 1), (2, 2), (2, 6), (2, 8), (2, 13),
        (3, 1),
        (4, 2), (4, 3), (4, 4), (4, 5), (4, 23),
    ]
    labels = {
        (2, 1): "State", (2, 2): "Error", (2, 6): "Fault", (2, 8): "Total clean time",
        (2, 13): "Total clean area", (3, 1): "Battery",
        (4, 2): "Clean time (min)", (4, 3): "Clean area (m²)",
        (4, 4): "Suction level", (4, 5): "Water level", (4, 23): "Mode",
    }
    results = get_props(token, device, all_props)
    for r in results:
        key = (r["siid"], r["piid"])
        label = labels.get(key, f"siid={r['siid']} piid={r['piid']}")
        val = r.get("value", "N/A")
        if key == (2, 1):
            val = f"{val} ({DEVICE_STATES.get(val, '?')})"
        print(f"{label:<25} {val}")

def cmd_devices(args):
    token = get_token(force_refresh=True)
    url = f"{_base_url(token)}/dreame-user-iot/iotuserbind/device/listV2"
    r = requests.post(url, headers=_headers(token), json={}, timeout=15)
    r.raise_for_status()
    records = r.json().get("data", {}).get("page", {}).get("records", [])
    for d in records:
        status = "online" if d.get("online") else "offline"
        print(f"{d.get('customName', d['model'])} — {d['did']} [{status}] battery={d.get('battery')}%")

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(prog="vacuum", description="Dreame X50 Ultra CLI")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("status", help="Current state, battery, error")
    sub.add_parser("start", help="Start full auto-clean")
    sub.add_parser("pause", help="Pause cleaning")
    sub.add_parser("dock", help="Return to dock")
    sub.add_parser("props", help="Dump all device properties")
    sub.add_parser("devices", help="List all devices on account")

    hist = sub.add_parser("history", help="Recent cleaning jobs")
    hist.add_argument("--limit", type=int, default=10, metavar="N")

    args = parser.parse_args()

    commands = {
        "status": cmd_status, "history": cmd_history,
        "start": cmd_start, "pause": cmd_pause, "dock": cmd_dock,
        "props": cmd_props, "devices": cmd_devices,
    }

    if args.command not in commands:
        parser.print_help()
        sys.exit(1)

    try:
        commands[args.command](args)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
