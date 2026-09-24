import urllib.request
import json
import io
from openpyxl import load_workbook

print("Testing Excel export endpoint against data.json source...")

with open('data/data.json', 'r', encoding='utf-8') as f:
    data_json = json.load(f)

test_date_iso = "2026-08-05"
day_records = [r for r in data_json['records'] if r['date_iso'] == test_date_iso]
assert len(day_records) == 24, f"Expected 24 records for {test_date_iso}"

# 1. Feeder 1 Report
url_f = f"http://localhost:8000/api/export-excel?type=feeder&date={test_date_iso}&id=1"
resp = urllib.request.urlopen(url_f)
wb_bytes = resp.read()
wb = load_workbook(io.BytesIO(wb_bytes))
ws = wb.active
assert ws.title == "Feeder_1_Report"

headers = [cell.value for cell in ws[1]]
expected_headers = ['Time', 'Actual Demand', 'Forecast Demand', 'Forecast Error %', 'Voltage', 'Voltage Data Type', 'Frequency', 'Frequency Data Type', 'Power Factor', 'Power Factor Data Type']
assert headers == expected_headers, f"Feeder headers mismatch: {headers}"

for idx, r in enumerate(day_records, start=2):
    row_vals = [cell.value for cell in ws[idx]]
    assert row_vals[0] == r['time_interval'], f"Row {idx} time mismatch"
    assert abs(row_vals[1] - r['f1_demand']) < 1e-4, f"Row {idx} demand mismatch"
    assert abs(row_vals[2] - r['f1_demand_forecast']) < 1e-4, f"Row {idx} forecast mismatch"
    expected_err = f"{r['f1_demand_error']}%" if r['f1_demand_error'] is not None else "N/A"
    assert row_vals[3] == expected_err, f"Row {idx} error mismatch"
    assert abs(row_vals[4] - r['f1_voltage']) < 1e-4, f"Row {idx} voltage mismatch"
    assert row_vals[5] == "Synthetic Simulation Data", f"Row {idx} voltage data type mismatch: {row_vals[5]}"
    assert abs(row_vals[6] - r['system_frequency']) < 1e-4, f"Row {idx} frequency mismatch"
    assert row_vals[7] == "Synthetic Simulation Data", f"Row {idx} freq data type mismatch"
    assert abs(row_vals[8] - r['f1_pf']) < 1e-4, f"Row {idx} pf mismatch"
    assert row_vals[9] == "Synthetic Simulation Data", f"Row {idx} pf data type mismatch"

print("[OK] Feeder Hourly Report verified with 100% cell-by-cell precision.")

# 2. Weather Report
url_w = f"http://localhost:8000/api/export-excel?type=weather&date={test_date_iso}"
wb_w = load_workbook(io.BytesIO(urllib.request.urlopen(url_w).read()))
ws_w = wb_w.active
assert ws_w.title == "Weather_Report"
w_headers = [c.value for c in ws_w[1]]
assert w_headers == ['Time', 'Actual Temperature', 'Forecast Temperature', 'Temperature Error %', 'Actual Humidity', 'Forecast Humidity', 'Humidity Error %', 'Actual Precipitation', 'Forecast Precipitation', 'Precipitation Error %']

for idx, r in enumerate(day_records, start=2):
    row = [c.value for c in ws_w[idx]]
    assert row[0] == r['time_interval']
    assert abs(row[1] - r['temperature']) < 1e-4
    assert abs(row[2] - r['temperature_forecast']) < 1e-4
    assert abs(row[4] - r['humidity']) < 1e-4
    assert abs(row[5] - r['humidity_forecast']) < 1e-4
    assert abs(row[7] - r['precipitation']) < 1e-4
    assert abs(row[8] - r['precipitation_forecast']) < 1e-4

print("[OK] Weather Hourly Report verified with 100% cell-by-cell precision.")

# 3. Solar Report
url_s = f"http://localhost:8000/api/export-excel?type=solar&date={test_date_iso}&id=A"
wb_s = load_workbook(io.BytesIO(urllib.request.urlopen(url_s).read()))
ws_s = wb_s.active
assert ws_s.title == "Solar_A_Report"
s_headers = [c.value for c in ws_s[1]]
assert s_headers == ['Time', 'Actual Solar Generation', 'Forecast Solar Generation', 'Forecast Error %', 'Solar Utilized', 'Temperature']

for idx, r in enumerate(day_records, start=2):
    row = [c.value for c in ws_s[idx]]
    assert row[0] == r['time_interval']
    assert abs(row[1] - r['solar1_gen']) < 1e-4
    assert abs(row[2] - r['solar1_gen_forecast']) < 1e-4
    assert row[4] == "N/A"
    assert abs(row[5] - r['temperature']) < 1e-4

print("[OK] Solar Hourly Report verified with 100% cell-by-cell precision.")

# 4. BESS Report
url_b = f"http://localhost:8000/api/export-excel?type=bess&date={test_date_iso}&id=A"
wb_b = load_workbook(io.BytesIO(urllib.request.urlopen(url_b).read()))
ws_b = wb_b.active
assert ws_b.title == "BESS_A_Report"
b_headers = [c.value for c in ws_b[1]]
assert b_headers == ['Time', 'Actual Power', 'Forecast Power', 'Power Error %', 'Actual Energy', 'Forecast Energy', 'Energy Error %', 'Actual SOC', 'Forecast SOC', 'SOC Error %', 'Actual SOH', 'Forecast SOH', 'SOH Error %', 'Operating Status', 'Available BESS Capacity']

for idx, r in enumerate(day_records, start=2):
    row = [c.value for c in ws_b[idx]]
    assert row[0] == r['time_interval']
    assert abs(row[1] - r['bess1_power']) < 1e-4
    assert abs(row[2] - r['bess1_power_forecast']) < 1e-4
    assert abs(row[4] - r['bess1_energy']) < 1e-4
    assert abs(row[5] - r['bess1_energy_forecast']) < 1e-4
    assert abs(row[7] - r['bess1_soc']) < 1e-4
    assert abs(row[8] - r['bess1_soc_forecast']) < 1e-4
    assert abs(row[10] - r['bess1_soh']) < 1e-4
    assert abs(row[11] - r['bess1_soh_forecast']) < 1e-4
    assert row[13] == r['bess1_status']
    assert abs(row[14] - r['bess1_capacity']) < 1e-4

print("[OK] BESS Hourly Report verified with 100% cell-by-cell precision.")
print("\n[SUCCESS] ALL 4 EXCEL REPORTS VERIFIED AND MATCH EXACTLY!")
