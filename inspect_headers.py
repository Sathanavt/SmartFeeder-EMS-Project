import pandas as pd

file_path = r"C:\Users\satha\Downloads\110_11KV SS - FEEDER DEMAND,SOLAR GENERATION & BESS DATA.xlsx"
df = pd.read_excel(file_path, sheet_name='11011KV-SS DATASETS', header=None, nrows=10)
for r in range(len(df)):
    row_vals = [str(x) if pd.notna(x) else "" for x in df.iloc[r].tolist()]
    print(f"Row {r}: {row_vals}")
