#!/usr/bin/env python3
"""Humidity-focused runtime report — track indoor RH against outdoor conditions,
cooling runtime, and fan-only runtime per day.

Usage:
  python3 scripts/humidity_report.py [--days=12] [--change=YYYY-MM-DD] [TOKEN]

--change marks a settings-change day and prints a before/after indoor-RH average
(handy for A/B-testing a fanMinOnTime or dehumidify change)."""
import sys, os, json, urllib.request, urllib.parse, datetime, collections

TOKEN_CACHE = os.path.expanduser("~/.cache/ecobee-skill/token.txt")
BASE = "https://api.ecobee.com/1"

def get_token():
    for a in sys.argv[1:]:
        if a.startswith("eyJ") or a.startswith("Bearer "):
            return a.replace("Bearer ", "").strip()
    if os.path.exists(TOKEN_CACHE):
        return open(TOKEN_CACHE).read().strip().replace("Bearer ", "")
    sys.exit("no token")

def api(path, params, token):
    url = f"{BASE}/{path}?format=json&" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)

def get_therm_id(token):
    tid = os.environ.get("ECOBEE_THERMOSTAT_ID")
    if tid:
        return tid
    sel = {"selectionType": "registered", "selectionMatch": ""}
    t = api("thermostat", {"body": json.dumps({"selection": sel})}, token)
    return t["thermostatList"][0]["identifier"]

def main():
    token = get_token()
    therm = get_therm_id(token)
    days_back = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--days=")), "12"))
    change_day = next((a.split("=")[1] for a in sys.argv if a.startswith("--change=")), None)
    end = datetime.date.today()
    start = end - datetime.timedelta(days=days_back - 1)
    cols = "outdoorTemp,outdoorHumidity,zoneAveTemp,zoneHumidity,zoneCoolTemp,compCool1,compCool2,fan"
    body = {"startDate": start.isoformat(), "endDate": end.isoformat(), "columns": cols,
            "selection": {"selectionType": "thermostats", "selectionMatch": therm}}
    rep = api("runtimeReport", {"body": json.dumps(body)}, token)
    names = cols.split(",")
    rows = rep["reportList"][0]["rowList"]
    D = collections.defaultdict(lambda: {"ot": [], "oh": [], "ih": [], "it": [],
                                         "set": [], "cool": 0.0, "fan": 0.0})
    for r in rows:
        p = r.rstrip(",").split(",")
        d = D[p[0]]
        v = dict(zip(names, p[2:]))
        def f(k):
            try: return float(v.get(k, "") or "nan")
            except: return float("nan")
        for key, col in (("ot","outdoorTemp"),("oh","outdoorHumidity"),
                         ("ih","zoneHumidity"),("it","zoneAveTemp"),("set","zoneCoolTemp")):
            x = f(col)
            if x == x: d[key].append(x)
        for c in ("compCool1","compCool2"):
            x = f(c);  d["cool"] += x if x == x else 0
        x = f("fan"); d["fan"] += x if x == x else 0

    def avg(l): return sum(l)/len(l) if l else float("nan")
    hdr = f"# Humidity deep-dive  {start} -> {end}"
    if change_day:
        hdr += f"   (settings change on {change_day})"
    print(hdr + "\n")
    print(f"{'Date':<12}{'Out°/RH%':>11}{'In RH% avg/max':>16}{'CoolHrs':>9}{'FanOnlyHrs':>12}")
    pre_ih, post_ih = [], []
    for date in sorted(D):
        d = D[date]
        if not d["ih"]: continue
        ihavg, ihmax = avg(d["ih"]), max(d["ih"])
        cool_h = d["cool"]/3600.0
        fan_only_h = max(0.0, (d["fan"] - d["cool"]))/3600.0
        mark = "  <- change" if date == change_day else ""
        print(f"{date:<12}{avg(d['ot']):>6.0f}/{avg(d['oh']):>3.0f}{ihavg:>10.0f}/{ihmax:<4.0f}{cool_h:>8.1f}h{fan_only_h:>10.1f}h{mark}")
        if change_day:
            (post_ih if date >= change_day else pre_ih).append(ihavg)
    if change_day and pre_ih and post_ih:
        print(f"\nAvg indoor RH  BEFORE {change_day}: {avg(pre_ih):.1f}%   "
              f"ON/AFTER: {avg(post_ih):.1f}%   change: {avg(post_ih)-avg(pre_ih):+.1f} pts")

    # current settings snapshot
    sel = {"selectionType": "thermostats", "selectionMatch": therm,
           "includeSettings": True, "includeRuntime": True}
    t = api("thermostat", {"body": json.dumps({"selection": sel})}, token)["thermostatList"][0]
    s, rt = t["settings"], t["runtime"]
    print(f"\nNow: indoor {rt.get('actualHumidity')}% RH, {rt.get('actualTemperature',0)/10:.0f}°F  |  "
          f"fanMinOnTime={s.get('fanMinOnTime')}  dehumidifyWithAC={s.get('dehumidifyWithAC')} "
          f"target={s.get('dehumidifierLevel')}%  overcool={s.get('dehumidifyOvercoolOffset',0)/10:.1f}°")

if __name__ == "__main__":
    main()
