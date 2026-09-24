import re
import json

with open('index.html', 'r', encoding='utf-8') as f:
    html = f.read()

views = re.findall(r'<section[^>]*id=["\'](view-[^"\']+)["\']', html)
print('--- Views found in index.html ---')
for v in views:
    print(' ', v)

canvases = re.findall(r'<canvas[^>]*id=["\']([^"\']+)["\']', html)
print('\n--- Canvas Charts found ---')
for c in canvases:
    print(' ', c)

tables = re.findall(r'<table[^>]*id=["\']([^"\']+)["\']|<tbody[^>]*id=["\']([^"\']+)["\']', html)
print('\n--- Tables / Tbodies found ---')
for t1, t2 in tables:
    print(' ', t1 or t2)

exports = re.findall(r'(export[A-Za-z0-9_]+|btn-export[A-Za-z0-9_-]*)', html)
print('\n--- Export elements / triggers in index.html ---')
print(' ', set(exports))

with open('static/js/app.js', 'r', encoding='utf-8') as f:
    app_js = f.read()

print('\n--- Methods in app.js ---')
methods = re.findall(r'^\s*([a-zA-Z0-9_]+)\s*\([^)]*\)\s*\{', app_js, re.M)
for m in methods:
    if any(k in m.lower() for k in ['render', 'navigate', 'export', 'load', 'handle', 'user', 'chart', 'modal', 'sim']):
        print(' ', m)

print('\n--- Checking data/data.json ---')
try:
    with open('data/data.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    print(' Meta:', data.get('meta'))
    print(' Dates count:', len(data.get('dates', [])))
    print(' Records count:', len(data.get('records', [])))
    first_rec = data.get('records', [])[0]
    keys = list(first_rec.keys())
    print(' Fields per record:', len(keys))
    forecast_keys = [k for k in keys if 'forecast' in k or 'error' in k]
    print(' Forecast & Error fields count:', len(forecast_keys))
    print(' Sample forecast keys:', forecast_keys[:8])
except Exception as e:
    print(' Error reading data.json:', e)
