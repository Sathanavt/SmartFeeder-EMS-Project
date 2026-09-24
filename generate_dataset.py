import pandas as pd
import numpy as np
import json
import math
import os

EXCEL_PATH = r"C:\Users\satha\Downloads\110_11KV SS - FEEDER DEMAND,SOLAR GENERATION & BESS DATA.xlsx"
OUTPUT_DIR = r"C:\Users\satha\.gemini\antigravity\scratch\smart_energy_management_system\data"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "data.json")
USERS_FILE = os.path.join(OUTPUT_DIR, "users.json")

print("Reading Excel dataset from:", EXCEL_PATH)
raw_df = pd.read_excel(EXCEL_PATH, sheet_name='11011KV-SS DATASETS', skiprows=4, header=None)

# Map columns
col_map = {
    0: 'sno', 1: 'date', 2: 'time_raw',
    3: 'f1_demand', 4: 'f2_demand', 5: 'f3_demand', 6: 'f4_demand',
    7: 'f5_demand', 8: 'f6_demand', 9: 'f7_demand', 10: 'f8_demand',
    11: 'solar1_gen', 13: 'solar2_gen',
    15: 'temperature', 16: 'humidity', 17: 'wind_speed', 18: 'precipitation',
    19: 'bess1_soc', 20: 'bess1_power', 21: 'bess1_energy', 22: 'bess1_soh', 23: 'bess1_capacity', 24: 'bess1_status',
    25: 'bess2_soc', 26: 'bess2_power', 27: 'bess2_energy', 28: 'bess2_soh', 29: 'bess2_capacity', 30: 'bess2_status'
}

cols_to_use = [k for k in col_map.keys()]
df = raw_df[cols_to_use].copy()
df.columns = [col_map[k] for k in cols_to_use]

# Time intervals normalization (00-01 .. 23-00)
intervals = [f"{i:02d}-{(i+1)%24:02d}" if (i+1)%24 != 0 else f"{i:02d}-00" for i in range(24)]
df['hour'] = [i % 24 for i in range(len(df))]
df['time_interval'] = [intervals[h] for h in df['hour']]
df['date_dt'] = pd.to_datetime(df['date'])
df['date_str'] = df['date_dt'].dt.strftime('%d-%m-%Y')
df['date_iso'] = df['date_dt'].dt.strftime('%Y-%m-%d')
df['day_of_week'] = df['date_dt'].dt.dayofweek

# Clean numeric values
num_cols = [
    'f1_demand', 'f2_demand', 'f3_demand', 'f4_demand',
    'f5_demand', 'f6_demand', 'f7_demand', 'f8_demand',
    'solar1_gen', 'solar2_gen',
    'temperature', 'humidity', 'wind_speed', 'precipitation',
    'bess1_soc', 'bess1_power', 'bess1_energy', 'bess1_soh', 'bess1_capacity',
    'bess2_soc', 'bess2_power', 'bess2_energy', 'bess2_soh', 'bess2_capacity'
]
for c in num_cols:
    df[c] = pd.to_numeric(df[c], errors='coerce').fillna(0.0)

# Bus totals dynamically calculated
df['bus1_demand'] = df['f1_demand'] + df['f2_demand'] + df['f3_demand'] + df['f4_demand']
df['bus2_demand'] = df['f5_demand'] + df['f6_demand'] + df['f7_demand'] + df['f8_demand']
df['total_demand'] = df['bus1_demand'] + df['bus2_demand']

# Clean status strings
df['bess1_status'] = df['bess1_status'].astype(str).str.strip().str.upper()
df['bess2_status'] = df['bess2_status'].astype(str).str.strip().str.upper()

# Solar Active / Inactive status
df['solar1_status'] = np.where(df['solar1_gen'] > 0.0, 'ACTIVE', 'INACTIVE')
df['solar2_status'] = np.where(df['solar2_gen'] > 0.0, 'ACTIVE', 'INACTIVE')

N = len(df)
print(f"Total rows in dataset: {N}")

# ==========================================
# SYNTHETIC ELECTRICAL DATA LAYER
# ==========================================
# Voltage targets:
# Bus: 10.85 - 11.15 kV (nominal 11.00 kV)
# Feeder: 10.75 - 11.10 kV
# Frequency: 49.90 - 50.10 Hz (typical 49.95 - 50.05 Hz)
# Power Factor: 0.90 - 0.99 (typical 0.93 - 0.98)
b1_max = df['bus1_demand'].max() or 1.0
b2_max = df['bus2_demand'].max() or 1.0
tot_max = df['total_demand'].max() or 1.0

v_bus1 = []
v_bus2 = []
freq_sys = []
v_feeders = {f'f{i}_voltage': [] for i in range(1, 9)}
pf_feeders = {f'f{i}_pf': [] for i in range(1, 9)}

for idx, row in df.iterrows():
    h = int(row['hour'])
    d_idx = idx // 24
    b1_d = float(row['bus1_demand'])
    b2_d = float(row['bus2_demand'])
    tot_d = float(row['total_demand'])
    
    # Bus 1 Voltage
    vb1 = 11.04 - (b1_d / b1_max) * 0.12 + 0.015 * math.cos(2 * math.pi * (h - 4) / 24)
    vb1 = round(float(np.clip(vb1, 10.88, 11.12)), 2)
    v_bus1.append(vb1)
    
    # Bus 2 Voltage
    vb2 = 11.04 - (b2_d / b2_max) * 0.12 + 0.015 * math.cos(2 * math.pi * (h - 3) / 24)
    vb2 = round(float(np.clip(vb2, 10.88, 11.12)), 2)
    v_bus2.append(vb2)
    
    # System & Bus Frequency
    f_val = 50.02 - (tot_d / tot_max) * 0.05 + 0.015 * math.sin(2 * math.pi * (h - 8) / 24 + d_idx * 0.1)
    f_val = round(float(np.clip(f_val, 49.93, 50.08)), 2)
    freq_sys.append(f_val)
    
    # Feeder Voltages & Power Factors
    for f in range(1, 9):
        f_demand = float(row[f'f{f}_demand'])
        f_max = df[f'f{f}_demand'].max() or 1.0
        parent_v = vb1 if f <= 4 else vb2
        
        vf = parent_v - 0.02 - (f_demand / f_max) * 0.07 + 0.005 * math.sin(f * 1.3 + h / 4.0)
        vf = round(float(np.clip(vf, 10.76, 11.08)), 2)
        v_feeders[f'f{f}_voltage'].append(vf)
        
        pf = 0.978 - (f_demand / (f_max * 1.1)) * 0.042 - 0.005 * math.sin(f * 1.7 + h / 3.0)
        pf = round(float(np.clip(pf, 0.91, 0.985)), 3)
        pf_feeders[f'f{f}_pf'].append(pf)

df['bus1_voltage'] = v_bus1
df['bus2_voltage'] = v_bus2
df['system_frequency'] = freq_sys
df['bus1_frequency'] = freq_sys
df['bus2_frequency'] = freq_sys
for k, v in v_feeders.items():
    df[k] = v
for k, v in pf_feeders.items():
    df[k] = v

df['bus1_pf'] = round((df['f1_pf'] + df['f2_pf'] + df['f3_pf'] + df['f4_pf']) / 4.0, 3)
df['bus2_pf'] = round((df['f5_pf'] + df['f6_pf'] + df['f7_pf'] + df['f8_pf']) / 4.0, 3)

# ==========================================
# DETERMINISTIC TIME-SERIES FORECASTING LAYER
# ==========================================
# Forecasts required:
# - Feeders 1..8 demand
# - Solar 1 & 2 generation
# - Temperature, Humidity, Precipitation
# - BESS 1 & 2: Power, Energy, SOC, SOH

forecast_targets = [
    'f1_demand', 'f2_demand', 'f3_demand', 'f4_demand',
    'f5_demand', 'f6_demand', 'f7_demand', 'f8_demand',
    'solar1_gen', 'solar2_gen',
    'temperature', 'humidity', 'precipitation',
    'bess1_power', 'bess1_energy', 'bess1_soc', 'bess1_soh',
    'bess2_power', 'bess2_energy', 'bess2_soc', 'bess2_soh'
]

hours = np.array(df['hour'].values)
dows = np.array(df['day_of_week'].values)

forecast_dict = {}
error_dict = {}

for target in forecast_targets:
    vals = df[target].values.astype(float)
    fc_vals = np.zeros(N)
    err_vals = [None] * N
    
    # Precompute hour and DOW means
    hourly_mean = {h: np.mean(vals[hours == h]) for h in range(24)}
    dow_hourly_mean = {(d, h): np.mean(vals[(dows == d) & (hours == h)]) for d in range(7) for h in range(24)}
    
    for i in range(N):
        h = hours[i]
        d = dows[i]
        base_h = hourly_mean[h]
        base_dh = dow_hourly_mean.get((d, h), base_h)
        
        if i >= 24:
            lag24 = vals[i - 24]
            start_idx = max(0, i - 24)
            roll_mean = np.mean(vals[start_idx:i])
            
            if 'solar' in target:
                if h < 6 or h > 18:
                    fc = 0.0
                else:
                    fc = 0.58 * lag24 + 0.42 * base_h
            elif 'soh' in target:
                fc = 0.92 * lag24 + 0.08 * base_h
            elif 'precipitation' in target:
                fc = 0.40 * lag24 + 0.40 * base_h + 0.20 * roll_mean
            elif 'temperature' in target or 'humidity' in target:
                fc = 0.50 * lag24 + 0.35 * base_dh + 0.15 * roll_mean
            elif 'bess' in target and 'power' in target:
                fc = 0.55 * lag24 + 0.45 * base_dh
            else:
                fc = 0.45 * lag24 + 0.40 * base_dh + 0.15 * roll_mean
        else:
            if 'solar' in target and (h < 6 or h > 18):
                fc = 0.0
            else:
                fc = base_dh
        
        # Enforce physical bounds
        if 'solar' in target or 'demand' in target or 'energy' in target or 'soc' in target or 'humidity' in target or 'precipitation' in target:
            fc = max(0.0, fc)
        if 'soc' in target:
            fc = min(100.0, fc)
        if 'soh' in target:
            fc = min(100.0, max(95.0, fc))
            
        fc = round(float(fc), 2)
        fc_vals[i] = fc
        
        # Absolute Percentage Error: ABS(Actual - Forecast) / ABS(Actual) * 100
        # If Actual == 0: N/A
        actual = vals[i]
        if abs(actual) > 0.0001:
            err = round(float(abs(actual - fc) / abs(actual) * 100.0), 2)
            err_vals[i] = err
        else:
            err_vals[i] = None # Represents N/A
            
    forecast_dict[f"{target}_forecast"] = fc_vals
    error_dict[f"{target}_error"] = err_vals

# Concat to avoid fragmentation warnings
df = pd.concat([df, pd.DataFrame(forecast_dict), pd.DataFrame(error_dict)], axis=1)

# Precalculate daily peak demand metrics for each date
unique_dates = df['date_iso'].unique().tolist()
daily_peaks = {}

for d_iso in unique_dates:
    day_df = df[df['date_iso'] == d_iso]
    day_peaks = {}
    
    # Feeders 1 to 8 peaks
    for f in range(1, 9):
        f_col = f'f{f}_demand'
        max_val = day_df[f_col].max()
        peak_rows = day_df[day_df[f_col] == max_val]
        peak_intervals = peak_rows['time_interval'].tolist()
        
        # Duration: count hours within 95% of peak
        sustained_count = (day_df[f_col] >= max_val * 0.95).sum()
        
        day_peaks[f'feeder_{f}'] = {
            'peak_demand_kw': round(float(max_val), 2),
            'peak_time': ", ".join(peak_intervals),
            'peak_duration': f"{sustained_count} Hour" if sustained_count == 1 else f"{sustained_count} Hours",
            'sustained_intervals': day_df[day_df[f_col] >= max_val * 0.95]['time_interval'].tolist()
        }
        
    # Bus 1 & Bus 2 peak
    for bus_num, b_col in [(1, 'bus1_demand'), (2, 'bus2_demand')]:
        max_val = day_df[b_col].max()
        peak_rows = day_df[day_df[b_col] == max_val]
        peak_intervals = peak_rows['time_interval'].tolist()
        sustained_count = (day_df[b_col] >= max_val * 0.95).sum()
        day_peaks[f'bus_{bus_num}'] = {
            'peak_demand_kw': round(float(max_val), 2),
            'peak_time': ", ".join(peak_intervals),
            'peak_duration': f"{sustained_count} Hour" if sustained_count == 1 else f"{sustained_count} Hours"
        }
        
    daily_peaks[d_iso] = day_peaks

# Convert dataset into clean records
records = []
for idx, row in df.iterrows():
    rec = {
        'id': int(row['sno']),
        'date_iso': str(row['date_iso']),
        'date_str': str(row['date_str']),
        'time_interval': str(row['time_interval']),
        'hour': int(row['hour']),
        
        # Feeder Demands
        'f1_demand': float(row['f1_demand']),
        'f2_demand': float(row['f2_demand']),
        'f3_demand': float(row['f3_demand']),
        'f4_demand': float(row['f4_demand']),
        'f5_demand': float(row['f5_demand']),
        'f6_demand': float(row['f6_demand']),
        'f7_demand': float(row['f7_demand']),
        'f8_demand': float(row['f8_demand']),
        
        # Bus Demands
        'bus1_demand': round(float(row['bus1_demand']), 2),
        'bus2_demand': round(float(row['bus2_demand']), 2),
        'total_demand': round(float(row['total_demand']), 2),
        
        # Solar
        'solar1_gen': float(row['solar1_gen']),
        'solar2_gen': float(row['solar2_gen']),
        'solar1_status': str(row['solar1_status']),
        'solar2_status': str(row['solar2_status']),
        'solar1_capacity_kw': 495.0,
        'solar2_capacity_kw': 420.0,
        
        # Weather
        'temperature': float(row['temperature']),
        'humidity': float(row['humidity']),
        'wind_speed': float(row['wind_speed']),
        'precipitation': float(row['precipitation']),
        
        # BESS 1
        'bess1_soc': float(row['bess1_soc']),
        'bess1_power': float(row['bess1_power']),
        'bess1_energy': float(row['bess1_energy']),
        'bess1_soh': float(row['bess1_soh']),
        'bess1_capacity': float(row['bess1_capacity']),
        'bess1_status': str(row['bess1_status']),
        
        # BESS 2
        'bess2_soc': float(row['bess2_soc']),
        'bess2_power': float(row['bess2_power']),
        'bess2_energy': float(row['bess2_energy']),
        'bess2_soh': float(row['bess2_soh']),
        'bess2_capacity': float(row['bess2_capacity']),
        'bess2_status': str(row['bess2_status']),
        
        # Synthetic Electrical Simulation Layer
        'bus1_voltage': float(row['bus1_voltage']),
        'bus2_voltage': float(row['bus2_voltage']),
        'system_frequency': float(row['system_frequency']),
        'bus1_frequency': float(row['bus1_frequency']),
        'bus2_frequency': float(row['bus2_frequency']),
        'bus1_pf': float(row['bus1_pf']),
        'bus2_pf': float(row['bus2_pf']),
        
        'f1_voltage': float(row['f1_voltage']),
        'f2_voltage': float(row['f2_voltage']),
        'f3_voltage': float(row['f3_voltage']),
        'f4_voltage': float(row['f4_voltage']),
        'f5_voltage': float(row['f5_voltage']),
        'f6_voltage': float(row['f6_voltage']),
        'f7_voltage': float(row['f7_voltage']),
        'f8_voltage': float(row['f8_voltage']),
        
        'f1_pf': float(row['f1_pf']),
        'f2_pf': float(row['f2_pf']),
        'f3_pf': float(row['f3_pf']),
        'f4_pf': float(row['f4_pf']),
        'f5_pf': float(row['f5_pf']),
        'f6_pf': float(row['f6_pf']),
        'f7_pf': float(row['f7_pf']),
        'f8_pf': float(row['f8_pf']),
        
        # Forecasts
        'f1_demand_forecast': float(row['f1_demand_forecast']),
        'f2_demand_forecast': float(row['f2_demand_forecast']),
        'f3_demand_forecast': float(row['f3_demand_forecast']),
        'f4_demand_forecast': float(row['f4_demand_forecast']),
        'f5_demand_forecast': float(row['f5_demand_forecast']),
        'f6_demand_forecast': float(row['f6_demand_forecast']),
        'f7_demand_forecast': float(row['f7_demand_forecast']),
        'f8_demand_forecast': float(row['f8_demand_forecast']),
        
        'solar1_gen_forecast': float(row['solar1_gen_forecast']),
        'solar2_gen_forecast': float(row['solar2_gen_forecast']),
        
        'temperature_forecast': float(row['temperature_forecast']),
        'humidity_forecast': float(row['humidity_forecast']),
        'precipitation_forecast': float(row['precipitation_forecast']),
        
        'bess1_power_forecast': float(row['bess1_power_forecast']),
        'bess1_energy_forecast': float(row['bess1_energy_forecast']),
        'bess1_soc_forecast': float(row['bess1_soc_forecast']),
        'bess1_soh_forecast': float(row['bess1_soh_forecast']),
        
        'bess2_power_forecast': float(row['bess2_power_forecast']),
        'bess2_energy_forecast': float(row['bess2_energy_forecast']),
        'bess2_soc_forecast': float(row['bess2_soc_forecast']),
        'bess2_soh_forecast': float(row['bess2_soh_forecast']),
        
        # Forecast Errors (% or None for N/A)
        'f1_demand_error': row['f1_demand_error'],
        'f2_demand_error': row['f2_demand_error'],
        'f3_demand_error': row['f3_demand_error'],
        'f4_demand_error': row['f4_demand_error'],
        'f5_demand_error': row['f5_demand_error'],
        'f6_demand_error': row['f6_demand_error'],
        'f7_demand_error': row['f7_demand_error'],
        'f8_demand_error': row['f8_demand_error'],
        
        'solar1_gen_error': row['solar1_gen_error'],
        'solar2_gen_error': row['solar2_gen_error'],
        
        'temperature_error': row['temperature_error'],
        'humidity_error': row['humidity_error'],
        'precipitation_error': row['precipitation_error'],
        
        'bess1_power_error': row['bess1_power_error'],
        'bess1_energy_error': row['bess1_energy_error'],
        'bess1_soc_error': row['bess1_soc_error'],
        'bess1_soh_error': row['bess1_soh_error'],
        
        'bess2_power_error': row['bess2_power_error'],
        'bess2_energy_error': row['bess2_energy_error'],
        'bess2_soc_error': row['bess2_soc_error'],
        'bess2_soh_error': row['bess2_soh_error']
    }
    records.append(rec)

# Dates metadata
dates_meta = []
for d_iso in unique_dates:
    d_dt = pd.to_datetime(d_iso)
    dates_meta.append({
        'iso': d_iso,
        'str': d_dt.strftime('%d-%m-%Y'),
        'display': d_dt.strftime('%d-%b-%Y')
    })

data_payload = {
    'meta': {
        'system_title': 'SMART ENERGY MANAGEMENT SYSTEM',
        'substation': '110/11 kV Distribution Substation',
        'nominal_voltage_kv': 11.0,
        'nominal_frequency_hz': 50.0,
        'solar1_capacity_kw': 495.0,
        'solar2_capacity_kw': 420.0,
        'total_records': len(records),
        'start_date': dates_meta[0]['display'],
        'end_date': dates_meta[-1]['display'],
        'total_days': len(dates_meta),
        'disclaimer': 'Electrical parameters (Voltage, Frequency, Power Factor) are synthetic simulation values generated for dashboard demonstration.'
    },
    'dates': dates_meta,
    'daily_peaks': daily_peaks,
    'records': records
}

print(f"Writing {len(records)} records to {OUTPUT_FILE}...")
with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
    json.dump(data_payload, f, indent=2)

print("Writing default users to:", USERS_FILE)
default_users = [
    {
        "id": "usr-1",
        "username": "admin",
        "password": "admin123",
        "name": "Chief Grid Controller",
        "role": "Administrator",
        "status": "Active",
        "created_at": "2026-08-01 08:00:00"
    },
    {
        "id": "usr-2",
        "username": "operator",
        "password": "operator123",
        "name": "Substation Shift Engineer",
        "role": "Operator",
        "status": "Active",
        "created_at": "2026-08-02 09:30:00"
    },
    {
        "id": "usr-3",
        "username": "analyst",
        "password": "analyst123",
        "name": "Renewables & Forecasting Analyst",
        "role": "Analyst",
        "status": "Active",
        "created_at": "2026-08-03 10:15:00"
    }
]

with open(USERS_FILE, 'w', encoding='utf-8') as f:
    json.dump(default_users, f, indent=2)

print("Dataset and users generated successfully!")
