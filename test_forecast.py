import pandas as pd
import numpy as np

# Load test data and evaluate forecasting
file_path = r"C:\Users\satha\Downloads\110_11KV SS - FEEDER DEMAND,SOLAR GENERATION & BESS DATA.xlsx"
raw_df = pd.read_excel(file_path, sheet_name='11011KV-SS DATASETS', skiprows=4, header=None)

series_to_test = {
    'f1_demand': 3,
    'f6_demand': 8,
    'solar1_gen': 11,
    'solar2_gen': 13,
    'temperature': 15,
    'humidity': 16,
    'precipitation': 18,
    'bess1_soc': 19,
    'bess1_power': 20,
    'bess1_energy': 21,
    'bess1_soh': 22
}

N = len(raw_df)
hours = np.array([i % 24 for i in range(N)])
dows = np.array([(i // 24) % 7 for i in range(N)])

print("Testing forecast model:")
for name, col_idx in series_to_test.items():
    vals = pd.to_numeric(raw_df[col_idx], errors='coerce').fillna(0.0).values
    
    # Calculate hourly profile and dow profile
    hourly_mean = {h: np.mean(vals[hours == h]) for h in range(24)}
    dow_hourly_mean = {(d, h): np.mean(vals[(dows == d) & (hours == h)]) for d in range(7) for h in range(24)}
    
    forecasts = np.zeros(N)
    for i in range(N):
        h = hours[i]
        d = dows[i]
        base_h = hourly_mean[h]
        base_dh = dow_hourly_mean.get((d, h), base_h)
        
        if i >= 24:
            lag24 = vals[i - 24]
            # Smooth rolling 24h mean
            start_idx = max(0, i - 24)
            roll_mean = np.mean(vals[start_idx:i])
            if 'solar' in name:
                if h < 6 or h > 18:
                    fc = 0.0
                else:
                    fc = 0.60 * lag24 + 0.40 * base_h
            elif 'soh' in name:
                fc = 0.90 * lag24 + 0.10 * base_h
            else:
                fc = 0.45 * lag24 + 0.40 * base_dh + 0.15 * roll_mean
        else:
            fc = base_dh
        
        # Ensure non-negative if original is non-negative
        if np.min(vals) >= 0:
            fc = max(0.0, fc)
        forecasts[i] = round(float(fc), 2)
        
    # Evaluate MAPE on non-zero actuals
    mask = vals > 0.1
    if np.sum(mask) > 0:
        ape = np.abs(vals[mask] - forecasts[mask]) / vals[mask] * 100.0
        mape = np.mean(ape)
        print(f"  {name:15s} -> Non-zero points: {np.sum(mask):4d} / {N}, Mean APE: {mape:5.2f}%")
    else:
        print(f"  {name:15s} -> All near zero")
