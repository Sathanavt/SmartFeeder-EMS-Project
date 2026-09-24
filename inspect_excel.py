import openpyxl
import pandas as pd
import json

file_path = r"C:\Users\satha\Downloads\110_11KV SS - FEEDER DEMAND,SOLAR GENERATION & BESS DATA.xlsx"
wb = openpyxl.load_workbook(file_path, read_only=True)
print("Sheet names:", wb.sheetnames)

for sheet in wb.sheetnames:
    print("\n--- Inspecting sheet:", sheet)
    df = pd.read_excel(file_path, sheet_name=sheet, nrows=10)
    print("Columns:", list(df.columns))
    print("Shape (first 10 rows):", df.shape)
    print("Head:\n", df.head(3))

# Read entire sheet 11011KV-SS DATASETS
target_sheet = None
for name in wb.sheetnames:
    if "110" in name and "SS" in name:
        target_sheet = name
        break

if not target_sheet:
    target_sheet = wb.sheetnames[0]

print("\nReading full target sheet:", target_sheet)
full_df = pd.read_excel(file_path, sheet_name=target_sheet)
print("Total rows:", len(full_df))
print("All columns:", list(full_df.columns))
print("Data types:\n", full_df.dtypes)
print("Sample first 5 rows of Date/Time:")
if 'DATE' in full_df.columns or 'Date' in full_df.columns:
    date_col = 'DATE' if 'DATE' in full_df.columns else 'Date'
    print(full_df[date_col].head(10).tolist())
if 'TIME' in full_df.columns or 'Time' in full_df.columns:
    time_col = 'TIME' if 'TIME' in full_df.columns else 'Time'
    print(full_df[time_col].head(15).tolist())

print("\nCheck null counts:")
print(full_df.isnull().sum()[full_df.isnull().sum() > 0])
