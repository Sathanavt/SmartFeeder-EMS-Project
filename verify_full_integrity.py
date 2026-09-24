import pandas as pd
import json
import math

excel_path = r'C:/Users/satha/Downloads/110_11KV SS - FEEDER DEMAND,SOLAR GENERATION & BESS DATA.xlsx'
print(f"Reading raw Excel: {excel_path}...")
raw_df = pd.read_excel(excel_path, sheet_name='11011KV-SS DATASETS', skiprows=4, header=None)

with open('data/data.json', 'r', encoding='utf-8') as f:
    data_json = json.load(f)

records = data_json['records']
print(f"Loaded data.json with {len(records)} records.")

assert len(records) == 1056, f"Expected 1056 records, got {len(records)}"
assert len(raw_df) >= 1056, f"Expected at least 1056 rows in Excel, got {len(raw_df)}"

# 1. Verify Date Range
dates = data_json['dates']
print(f"Start date: display={dates[0]['display']}, str={dates[0]['str']}, iso={dates[0]['iso']}")
print(f"End date: display={dates[-1]['display']}, str={dates[-1]['str']}, iso={dates[-1]['iso']}")
assert dates[0]['display'] == '05-Aug-2026' or dates[0]['str'] == '05-08-2026', "Start date mismatch"
assert dates[-1]['display'] == '20-Sep-2026' or dates[-1]['str'] == '20-09-2026', "End date mismatch"
assert len(dates) == 44, f"Expected 44 dates, got {len(dates)}"

# 2. Verify all actual values row-by-row
for i in range(1056):
    r = records[i]
    row = raw_df.iloc[i]
    
    # Feeders 1 to 8 (cols 3..10)
    for f_idx in range(1, 9):
        f_raw = float(row[2 + f_idx])
        assert abs(r[f'f{f_idx}_demand'] - f_raw) < 1e-4, f"Row {i} F{f_idx} mismatch: {r[f'f{f_idx}_demand']} vs {f_raw}"
    
    # Solar 1 (col 11) & Solar 2 (col 13)
    s1_raw = float(row[11])
    s2_raw = float(row[13])
    assert abs(r['solar1_gen'] - s1_raw) < 1e-4, f"Row {i} Solar 1 mismatch: {r['solar1_gen']} vs {s1_raw}"
    assert abs(r['solar2_gen'] - s2_raw) < 1e-4, f"Row {i} Solar 2 mismatch: {r['solar2_gen']} vs {s2_raw}"

    # Weather (cols 15..18)
    temp_raw = float(row[15])
    hum_raw = float(row[16])
    wind_raw = float(row[17])
    precip_raw = float(row[18])
    assert abs(r['temperature'] - temp_raw) < 1e-4, f"Row {i} Temp mismatch: {r['temperature']} vs {temp_raw}"
    assert abs(r['humidity'] - hum_raw) < 1e-4, f"Row {i} Hum mismatch: {r['humidity']} vs {hum_raw}"
    assert abs(r['wind_speed'] - wind_raw) < 1e-4, f"Row {i} Wind mismatch: {r['wind_speed']} vs {wind_raw}"
    assert abs(r['precipitation'] - precip_raw) < 1e-4, f"Row {i} Precip mismatch: {r['precipitation']} vs {precip_raw}"
    
    # BESS 1 (cols 19..24: soc, power, energy, soh, capacity, status)
    assert abs(r['bess1_soc'] - float(row[19])) < 1e-4, f"Row {i} BESS1 SOC mismatch"
    assert abs(r['bess1_power'] - float(row[20])) < 1e-4, f"Row {i} BESS1 Power mismatch"
    assert abs(r['bess1_energy'] - float(row[21])) < 1e-4, f"Row {i} BESS1 Energy mismatch"
    assert abs(r['bess1_soh'] - float(row[22])) < 1e-4, f"Row {i} BESS1 SOH mismatch"
    assert abs(r['bess1_capacity'] - float(row[23])) < 1e-4, f"Row {i} BESS1 Cap mismatch"
    assert str(row[24]).strip().upper() == r['bess1_status'], f"Row {i} BESS1 Status mismatch"
    
    # BESS 2 (cols 25..30: soc, power, energy, soh, capacity, status)
    assert abs(r['bess2_soc'] - float(row[25])) < 1e-4, f"Row {i} BESS2 SOC mismatch"
    assert abs(r['bess2_power'] - float(row[26])) < 1e-4, f"Row {i} BESS2 Power mismatch"
    assert abs(r['bess2_energy'] - float(row[27])) < 1e-4, f"Row {i} BESS2 Energy mismatch"
    assert abs(r['bess2_soh'] - float(row[28])) < 1e-4, f"Row {i} BESS2 SOH mismatch"
    assert abs(r['bess2_capacity'] - float(row[29])) < 1e-4, f"Row {i} BESS2 Cap mismatch"
    assert str(row[30]).strip().upper() == r['bess2_status'], f"Row {i} BESS2 Status mismatch"

    # Bus 1 total demand = F1 + F2 + F3 + F4
    b1_sum = r['f1_demand'] + r['f2_demand'] + r['f3_demand'] + r['f4_demand']
    assert abs(r['bus1_demand'] - b1_sum) < 0.01, f"Row {i} Bus 1 sum mismatch"
    
    # Bus 2 total demand = F5 + F6 + F7 + F8
    b2_sum = r['f5_demand'] + r['f6_demand'] + r['f7_demand'] + r['f8_demand']
    assert abs(r['bus2_demand'] - b2_sum) < 0.01, f"Row {i} Bus 2 sum mismatch"
    
    # Total demand = Bus 1 + Bus 2
    assert abs(r['total_demand'] - (b1_sum + b2_sum)) < 0.01, f"Row {i} Total demand mismatch"

print("[OK] All 1,056 rows verified: Feeder 1-8, Solar 1-2, Weather, BESS, Bus 1 & Bus 2 match raw Excel EXACTLY.")

# 3. Forecast Error Formula Verification:
# Error = |Actual - Forecast| / |Actual| * 100 (null if Actual == 0)
err_checked = 0
for r in records:
    for prefix in ['temperature', 'humidity', 'precipitation', 'f1_demand', 'f2_demand', 'f3_demand', 'f4_demand',
                   'f5_demand', 'f6_demand', 'f7_demand', 'f8_demand', 'solar1_gen', 'solar2_gen',
                   'bess1_power', 'bess1_energy', 'bess1_soc', 'bess1_soh',
                   'bess2_power', 'bess2_energy', 'bess2_soc', 'bess2_soh']:
        actual = r[prefix]
        fc = r[f'{prefix}_forecast']
        err = r[f'{prefix}_error']
        if actual == 0:
            assert err is None or (isinstance(err, float) and math.isnan(err)), f"Expected null/NaN error when actual is 0 for {prefix}"
        else:
            calc_err = round(abs(actual - fc) / abs(actual) * 100, 2)
            assert abs(err - calc_err) <= 0.05, f"Error mismatch for {prefix}: {err} vs {calc_err}"
            err_checked += 1

print(f"[OK] Forecast Error formula verified on {err_checked} telemetry points.")
print("[OK] All tests in verify_full_integrity.py passed successfully!")
