#!/usr/bin/env python3
"""9-day runtime/performance report for an ecobee (heat-wave / "can the AC keep up?"
check). Reuses cached token or --token / a token passed as an argument."""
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
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}",
                                               "Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)

def get_therm_id(token):
    """runtimeReport requires an explicit thermostat id. Use ECOBEE_THERMOSTAT_ID if set,
    otherwise discover the account's registered thermostat automatically."""
    tid = os.environ.get("ECOBEE_THERMOSTAT_ID")
    if tid:
        return tid
    sel = {"selectionType": "registered", "selectionMatch": ""}
    t = api("thermostat", {"body": json.dumps({"selection": sel})}, token)
    return t["thermostatList"][0]["identifier"]

def main():
    token = get_token()
    therm = get_therm_id(token)
    end = datetime.date.today()
    start = end - datetime.timedelta(days=8)   # 9 days inclusive
    cols = "outdoorTemp,zoneAveTemp,zoneCoolTemp,zoneHeatTemp,compCool1,compCool2,fan,zoneHvacMode"
    body = {"startDate": start.isoformat(), "endDate": end.isoformat(), "columns": cols,
            "selection": {"selectionType": "thermostats", "selectionMatch": therm}}
    rep = api("runtimeReport", {"body": json.dumps(body)}, token)

    colnames = cols.split(",")
    rows = rep["reportList"][0]["rowList"]
    days = collections.defaultdict(lambda: {"otemps": [], "itemps": [], "sets": [],
                                            "cool_s": 0, "fan_s": 0, "n": 0})
    for r in rows:
        # format: "YYYY-MM-DD,HH:MM:SS,v1,v2,..."
        parts = r.rstrip(",").split(",")
        date, _time = parts[0], parts[1]
        vals = dict(zip(colnames, parts[2:]))
        d = days[date]
        def f(k):
            try: return float(vals.get(k, "") or "nan")
            except: return float("nan")
        ot, it, st = f("outdoorTemp"), f("zoneAveTemp"), f("zoneCoolTemp")
        if ot == ot: d["otemps"].append(ot)
        if it == it: d["itemps"].append(it)
        if st == st: d["sets"].append(st)
        for k in ("compCool1", "compCool2"):
            v = f(k)
            if v == v: d["cool_s"] += v
        fv = f("fan")
        if fv == fv: d["fan_s"] += fv
        d["n"] += 1

    print(f"# Ecobee 9-day performance  {start} → {end}\n")
    print(f"{'Date':<12}{'Out avg/max':>14}{'In avg/max':>13}{'Set avg':>9}{'Cool hrs':>10}{'Over set':>10}")
    tot_cool = 0
    for date in sorted(days):
        d = days[date]
        if not d["itemps"]: continue
        oavg = sum(d["otemps"])/len(d["otemps"]) if d["otemps"] else 0
        omax = max(d["otemps"]) if d["otemps"] else 0
        iavg = sum(d["itemps"])/len(d["itemps"])
        imax = max(d["itemps"])
        savg = sum(d["sets"])/len(d["sets"]) if d["sets"] else 0
        cool_hrs = d["cool_s"]/3600.0
        tot_cool += cool_hrs
        over = imax - savg  # how far above cool setpoint it drifted (kept up?)
        print(f"{date:<12}{oavg:>7.0f}/{omax:<5.0f}{iavg:>7.1f}/{imax:<4.1f}{savg:>9.1f}{cool_hrs:>9.1f}h{over:>+9.1f}")
    print(f"\nTotal cooling runtime over window: {tot_cool:.1f} hrs (avg {tot_cool/max(len(days),1):.1f} hrs/day)")

    # min/max + comfort settings
    sel = {"selectionType": "thermostats", "selectionMatch": therm,
           "includeSettings": True, "includeProgram": True, "includeRuntime": True}
    t = api("thermostat", {"body": json.dumps({"selection": sel})}, token)["thermostatList"][0]
    s, rt = t["settings"], t["runtime"]
    print("\n# Min/Max & key settings")
    print(f"HVAC mode: {s.get('hvacMode')}   currently: heat {rt['desiredHeat']/10:.0f} / cool {rt['desiredCool']/10:.0f}")
    print(f"Allowed range: heatMin {s.get('heatMinTemp',0)/10:.0f}  heatMax {s.get('heatMaxTemp',0)/10:.0f}  "
          f"coolMin {s.get('coolMinTemp',0)/10:.0f}  coolMax {s.get('coolMaxTemp',0)/10:.0f}")
    print(f"Cool differential/stage: {s.get('coolStages')} stages · fanMinOnTime {s.get('fanMinOnTime')} min/hr · "
          f"heatCoolMinDelta {s.get('heatCoolMinDelta',0)/10:.0f}")
    print("Comfort profiles:")
    for c in t["program"]["climates"]:
        print(f"  {c['name']:<12} heat {c['heatTemp']/10:.0f}  cool {c['coolTemp']/10:.0f}")

if __name__ == "__main__":
    main()
