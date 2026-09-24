import pandas as pd
import numpy as np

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

print("Sample 3 rows normalized date/time:")
print(df[['date_str', 'time_interval', 'hour']].head(3))
print("Sample 3 rows last:")
print(df[['date_str', 'time_interval', 'hour']].tail(3))
print("Unique dates count:", df['date_iso'].nunique())
print("Date range:", df['date_iso'].min(), "to", df['date_iso'].max())
