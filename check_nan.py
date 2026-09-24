import json
import re

with open('data/data.json', 'r', encoding='utf-8') as f:
    text = f.read()

matches = [m.start() for m in re.finditer(r'\bNaN\b', text)]
print(f'Total occurrences of NaN in data.json: {len(matches)}')
for pos in matches[:10]:
    start = max(0, pos - 40)
    end = min(len(text), pos + 40)
    print(f"Context: {text[start:end]}")
