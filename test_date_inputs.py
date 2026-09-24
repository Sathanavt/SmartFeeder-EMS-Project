with open('index.html', encoding='utf-8') as f:
    html = f.read()

import re
inputs = re.findall(r'<input[^>]*type=[\'"]date[\'"][^>]*>', html)
print('Date inputs in HTML:')
for inp in inputs:
    print(' ', inp)

with open('static/js/app.js', encoding='utf-8') as f:
    app = f.read()

calls = re.findall(r'handleCalendarChange\([^)]*\)', app)
print('handleCalendarChange calls in app.js:', calls)
