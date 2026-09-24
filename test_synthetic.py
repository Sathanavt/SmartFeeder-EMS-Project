import pandas as pd
import numpy as np
import json
import math

file_path = r"C:\Users\satha\Downloads\110_11KV SS - FEEDER DEMAND,SOLAR GENERATION & BESS DATA.xlsx"
raw_df = pd.read_excel(file_path, sheet_name='11011KV-SS DATASETS', skiprows=4, header=None)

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

intervals = [f"{i:02d}-{(i+1)%24:02d}" if (i+1)%24 != 0 else f"{i:02d}-00" for i in range(24)]
df['hour'] = [i % 24 for i in range(len(df))]
df['time_interval'] = [intervals[h] for h in df['hour']]
df['date_dt'] = pd.to_datetime(df['date'])
df['date_str'] = df['date_dt'].dt.strftime('%d-%m-%Y')
df['date_iso'] = df['date_dt'].dt.strftime('%Y-%m-%d')
df['day_of_week'] = df['date_dt'].dt.dayofweek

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

# Bus 1 Demand and Bus 2 Demand
df['bus1_demand'] = df['f1_demand'] + df['f2_demand'] + df['f3_demand'] + df['f4_demand']
df['bus2_demand'] = df['f5_demand'] + df['f6_demand'] + df['f7_demand'] + df['f8_demand']
df['total_demand'] = df['bus1_demand'] + df['bus2_demand']

# Max values for normalization
b1_max = df['bus1_demand'].max()
b2_max = df['bus2_demand'].max()
tot_max = df['total_demand'].max()

# SYNTHETIC ELECTRICAL DATA LAYER (Deterministic models)
# Bus voltage: Target 10.85 - 11.15 kV, nominal 11.00 kV
# Feeder voltage: Target 10.75 - 11.10 kV
# Frequency: Target 49.90 - 50.10 Hz, typical 49.95 - 50.05 Hz
# Power factor: Target 0.90 - 0.99, typical 0.93 - 0.98

v_bus1 = []
v_bus2 = []
freq_sys = []
freq_bus1 = []
freq_bus2 = []
v_feeders = {f'f{i}_voltage': [] for i in range(1, 9)}
pf_feeders = {f'f{i}_pf': [] for i in range(1, 9)}

for idx, row in df.iterrows():
    h = int(row['hour'])
    d_idx = idx // 24
    b1_d = float(row['bus1_demand'])
    b2_d = float(row['bus2_demand'])
    tot_d = float(row['total_demand'])
    
    # Bus 1 Voltage: base ~ 11.03, drops slightly with loading, small diurnal smoothing
    # Drop range: 0 to 0.12 kV. Diurnal variation: +- 0.015 kV
    vb1 = 11.04 - (b1_d / b1_max) * 0.12 + 0.015 * math.cos(2 * math.pi * (h - 4) / 24)
    vb1 = round(float(np.clip(vb1, 10.88, 11.12)), 2)
    v_bus1.append(vb1)
    
    vb2 = 11.04 - (b2_d / b2_max) * 0.12 + 0.015 * math.cos(2 * math.pi * (h - 3) / 24)
    vb2 = round(float(np.clip(vb2, 10.88, 11.12)), 2)
    v_bus2.append(vb2)
    
    # Frequency: base 50.02, drops slightly with total demand
    # Total drop ~ 0.05 Hz, small smooth wave +- 0.02 Hz
    f_val = 50.02 - (tot_d / tot_max) * 0.05 + 0.015 * math.sin(2 * math.pi * (h - 8) / 24 + d_idx * 0.1)
    f_val = round(float(np.clip(f_val, 49.93, 50.08)), 2)
    freq_sys.append(f_val)
    freq_bus1.append(f_val)
    freq_bus2.append(f_val)
    
    # Feeder voltages & Power Factors
    for f in range(1, 9):
        f_demand = float(row[f'f{f}_demand'])
        f_max = df[f'f{f}_demand'].max() or 1.0
        parent_v = vb1 if f <= 4 else vb2
        
        # Line drop: between 0.02 and 0.09 kV based on feeder loading
        vf = parent_v - 0.02 - (f_demand / f_max) * 0.07 + 0.005 * math.sin(f * 1.3 + h / 4.0)
        vf = round(float(np.clip(vf, 10.76, 11.08)), 2)
        v_feeders[f'f{f}_voltage'].append(vf)
        
        # PF: high at low loading (~0.98), lower at peak loading (~0.93)
        pf = 0.978 - (f_demand / (f_max * 1.1)) * 0.042 - 0.005 * math.sin(f * 1.7 + h / 3.0)
        pf = round(float(np.clip(pf, 0.91, 0.985)), 3)
        pf_feeders[f'f{f}_pf'].append(pf)

df['bus1_voltage'] = v_bus1
df['bus2_voltage'] = v_bus2
df['system_frequency'] = freq_sys
df['bus1_frequency'] = freq_bus1
df['bus2_frequency'] = freq_bus2
for k, v in v_feeders.items():
    df[k] = v
for k, v in pf_feeders.items():
    df[k] = v

# Bus PF: average of feeder PFs
df['bus1_pf'] = round((df['f1_pf'] + df['f2_pf'] + df['f3_pf'] + df['f4_pf']) / 4.0, 3)
df['bus2_pf'] = round((df['f5_pf'] + df['f6_pf'] + df['f7_pf'] + df['f8_pf']) / 4.0, 3)

print("Synthetic electrical summary:")
print("Bus 1 Voltage range:", df['bus1_voltage'].min(), "-", df['bus1_voltage'].max())
print("Bus 2 Voltage range:", df['bus2_voltage'].min(), "-", df['bus2_voltage'].max())
print("Feeder 1-8 Voltage overall range:", min([df[f'f{i}_voltage'].min() for i in range(1, 9)]), "-", max([df[f'f{i}_voltage'].max() for i in range(1, 9)]))
print("Frequency range:", df['system_frequency'].min(), "-", df['system_frequency'].max())
print("Feeder 1-8 PF range:", min([df[f'f{i}_pf'].min() for i in range(1, 9)]), "-", max([df[f'f{i}_pf'].max() for i in range(1, 9)]))
