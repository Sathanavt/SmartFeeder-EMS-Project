import pandas as pd

file_path = r"C:\Users\satha\Downloads\110_11KV SS - FEEDER DEMAND,SOLAR GENERATION & BESS DATA.xlsx"
df = pd.read_excel(file_path, sheet_name='11011KV-SS DATASETS', skiprows=4, header=None)

# Take first day (24 rows)
first_day_times = df.iloc[:24, 2].tolist()
print("First day times:", first_day_times)

# Check all unique time representations across the whole dataset
all_times = df[2].dropna().tolist()
time_types = set([type(t) for t in all_times])
print("Time types:", time_types)

# Let's inspect the 24 modulo indices
for h in range(24):
    sample = [df.iloc[d*24 + h, 2] for d in range(min(5, len(df)//24))]
    print(f"Hour index {h:02d}: {sample}")
