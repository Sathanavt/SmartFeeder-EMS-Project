with open('index.html', encoding='utf-8') as f:
    html = f.read()

ids = [
    'home-b1-demand', 'home-b1-voltage', 'home-b1-frequency', 'home-b1-pf',
    'home-b1-solar-status', 'home-b1-bess-status', 'home-b1-bess-soc',
    'home-b2-demand', 'home-b2-voltage', 'home-b2-frequency', 'home-b2-pf',
    'home-b2-solar-status', 'home-b2-bess-status', 'home-b2-bess-soc',
    'home-weather-temp', 'home-weather-humidity', 'home-weather-precip', 'home-weather-wind',
    'sld-total-demand', 'sld-b1-load', 'sld-b2-load', 'sld-solar1-gen', 'sld-solar2-gen', 'sld-bess1-p', 'sld-bess2-p',
    'b1-f1-demand', 'b1-f1-voltage', 'b1-f1-frequency', 'b1-f1-pf',
    'b1-solar-gen', 'b1-bess-soc', 'b1-bess-power',
    'b2-f5-demand', 'b2-f5-voltage', 'b2-f5-frequency', 'b2-f5-pf',
    'b2-solar-gen', 'b2-bess-soc', 'b2-bess-power',
    'feeder-peak-val', 'feeder-peak-time', 'feeder-peak-duration',
    'weather-error-tbody', 'feeder-error-tbody', 'solar-error-tbody', 'bess-error-tbody'
]

missing = [i for i in ids if f'id="{i}"' not in html and f"id='{i}'" not in html]
print('Missing IDs count:', len(missing))
if missing:
    print('Missing IDs:', missing)
else:
    print('ALL element IDs exist in index.html!')
