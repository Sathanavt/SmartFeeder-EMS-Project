import urllib.request
import json

base_url = "http://localhost:8000"

# 1. Test /api/status
resp = urllib.request.urlopen(f"{base_url}/api/status")
assert resp.status == 200
status = json.loads(resp.read().decode('utf-8'))
print("[OK] /api/status ->", status)

# 2. Test /api/dates
resp = urllib.request.urlopen(f"{base_url}/api/dates")
assert resp.status == 200
dates = json.loads(resp.read().decode('utf-8'))
print(f"[OK] /api/dates -> {len(dates)} dates available ({dates[0]['iso']} to {dates[-1]['iso']})")

# 3. Test /api/telemetry
resp = urllib.request.urlopen(f"{base_url}/api/telemetry?date=2026-08-05&hour=12")
assert resp.status == 200
telem = json.loads(resp.read().decode('utf-8'))
print(f"[OK] /api/telemetry -> Total Demand: {telem['total_demand']} kW, Bus 1: {telem['bus1_demand']} kW, Bus 2: {telem['bus2_demand']} kW")

# 4. Test /api/feeders
resp = urllib.request.urlopen(f"{base_url}/api/feeders?date=2026-08-05")
assert resp.status == 200
feeders = json.loads(resp.read().decode('utf-8'))
print(f"[OK] /api/feeders -> {len(feeders['records'])} records, Peaks keys: {list(feeders['peaks'].keys())[:4]}")

# 5. Test /api/weather
resp = urllib.request.urlopen(f"{base_url}/api/weather?date=2026-08-05")
assert resp.status == 200
weather = json.loads(resp.read().decode('utf-8'))
print(f"[OK] /api/weather -> {len(weather['records'])} records")

# 6. Test /api/solar
resp = urllib.request.urlopen(f"{base_url}/api/solar?date=2026-08-05&id=A")
assert resp.status == 200
solar = json.loads(resp.read().decode('utf-8'))
print(f"[OK] /api/solar -> {len(solar['records'])} records")

# 7. Test /api/bess
resp = urllib.request.urlopen(f"{base_url}/api/bess?date=2026-08-05&id=A")
assert resp.status == 200
bess = json.loads(resp.read().decode('utf-8'))
print(f"[OK] /api/bess -> {len(bess['records'])} records")

# 8. Test /api/data
resp = urllib.request.urlopen(f"{base_url}/api/data")
assert resp.status == 200
full_data = json.loads(resp.read().decode('utf-8'))
print(f"[OK] /api/data -> {len(full_data['records'])} total records, Meta: {full_data['meta']['system_title']}")

print("\n[SUCCESS] ALL BACKEND REST API ENDPOINTS FULLY ENABLED AND OPERATIONAL!")
