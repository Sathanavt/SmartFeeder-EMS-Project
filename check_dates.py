import pandas as pd

file_path = r"C:\Users\satha\Downloads\110_11KV SS - FEEDER DEMAND,SOLAR GENERATION & BESS DATA.xlsx"
df = pd.read_excel(file_path, sheet_name='11011KV-SS DATASETS', skiprows=4, header=None)

print(f"Data shape (starting from row 4): {df.shape}")
print("First row:", df.iloc[0].values[:5])
print("Last row:", df.iloc[-1].values[:5])

# Print Date column unique values or head/tail
dates = df[1].dropna().tolist()
print(f"Total date entries: {len(dates)}")
print("First 3 dates:", dates[:3])
print("Last 3 dates:", dates[-3:])
