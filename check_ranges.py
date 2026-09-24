import pandas as pd
import numpy as np

file_path = r"C:\Users\satha\Downloads\110_11KV SS - FEEDER DEMAND,SOLAR GENERATION & BESS DATA.xlsx"
df = pd.read_excel(file_path, sheet_name='11011KV-SS DATASETS', skiprows=4, header=None)

f1_4 = df[[3, 4, 5, 6]].apply(pd.to_numeric, errors='coerce').sum(axis=1)
f5_8 = df[[7, 8, 9, 10]].apply(pd.to_numeric, errors='coerce').sum(axis=1)
total = f1_4 + f5_8

print(f"Bus 1 Demand: min={f1_4.min():.2f}, mean={f1_4.mean():.2f}, max={f1_4.max():.2f}")
print(f"Bus 2 Demand: min={f5_8.min():.2f}, mean={f5_8.mean():.2f}, max={f5_8.max():.2f}")
print(f"Total Demand: min={total.min():.2f}, mean={total.mean():.2f}, max={total.max():.2f}")

for f in range(1, 9):
    col = df[f + 2].apply(pd.to_numeric, errors='coerce')
    print(f"Feeder {f}: min={col.min():.2f}, mean={col.mean():.2f}, max={col.max():.2f}")
