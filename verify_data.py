import pandas as pd

file_path = r"C:\Users\satha\Downloads\110_11KV SS - FEEDER DEMAND,SOLAR GENERATION & BESS DATA.xlsx"
df = pd.read_excel(file_path, sheet_name='11011KV-SS DATASETS', skiprows=4, header=None)

# Let's map column names according to row 2 and 3
col_map = {
    0: 'sno',
    1: 'date',
    2: 'time_raw',
    3: 'f1_demand',
    4: 'f2_demand',
    5: 'f3_demand',
    6: 'f4_demand',
    7: 'f5_demand',
    8: 'f6_demand',
    9: 'f7_demand',
    10: 'f8_demand',
    11: 'solar1_gen',
    12: 'empty_12',
    13: 'solar2_gen',
    14: 'empty_14',
    15: 'temperature',
    16: 'humidity',
    17: 'wind_speed',
    18: 'precipitation',
    19: 'bess1_soc',
    20: 'bess1_power',
    21: 'bess1_energy',
    22: 'bess1_soh',
    23: 'bess1_capacity',
    24: 'bess1_status',
    25: 'bess2_soc',
    26: 'bess2_power',
    27: 'bess2_energy',
    28: 'bess2_soh',
    29: 'bess2_capacity',
    30: 'bess2_status'
}

df = df.rename(columns=col_map)
# Drop empty columns
df = df.drop(columns=['empty_12', 'empty_14'])

print("Total rows:", len(df))
print("\nBESS 1 Operating Status unique values:", df['bess1_status'].unique())
print("BESS 2 Operating Status unique values:", df['bess2_status'].unique())

numeric_cols = [
    'f1_demand', 'f2_demand', 'f3_demand', 'f4_demand',
    'f5_demand', 'f6_demand', 'f7_demand', 'f8_demand',
    'solar1_gen', 'solar2_gen',
    'temperature', 'humidity', 'wind_speed', 'precipitation',
    'bess1_soc', 'bess1_power', 'bess1_energy', 'bess1_soh', 'bess1_capacity',
    'bess2_soc', 'bess2_power', 'bess2_energy', 'bess2_soh', 'bess2_capacity'
]

for c in numeric_cols:
    df[c] = pd.to_numeric(df[c], errors='coerce')

print("\nSummary statistics:")
print(df[numeric_cols].describe().T[['min', 'mean', 'max']])
