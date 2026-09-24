import urllib.request
import json
import io
import openpyxl
import os
import subprocess
import time

def test_cloud_endpoints():
    base = "http://localhost:8000"
    print("Testing SmartFeeder Cloud-Ready Backend Endpoints on:", base)
    
    # 1. Health check
    with urllib.request.urlopen(f"{base}/health") as resp:
        assert resp.status == 200
        health = json.loads(resp.read().decode())
        print("  [PASS] /health =>", health)
        assert health["status"] == "UP"
        assert health["service"] == "SmartFeeder SCADA EMS"

    # 2. Substation Status API
    with urllib.request.urlopen(f"{base}/api/status") as resp:
        assert resp.status == 200
        status = json.loads(resp.read().decode())
        print("  [PASS] /api/status => Substation:", status["substation"], "| Total Records:", status["total_records"])
        assert status["status"] == "ONLINE"
        assert status["total_records"] == 1056

    # 3. Static data JSON
    with urllib.request.urlopen(f"{base}/data/data.json") as resp:
        assert resp.status == 200
        data_len = len(resp.read())
        print(f"  [PASS] /data/data.json => Successfully fetched {data_len} bytes")
        assert data_len > 3_000_000

    # 4. In-Memory Excel Generation (all 4 report types)
    for rtype, rparams in [
        ('feeder', 'type=feeder&date=2026-08-05&id=1'),
        ('weather', 'type=weather&date=2026-08-05'),
        ('solar', 'type=solar&date=2026-08-05&id=A'),
        ('bess', 'type=bess&date=2026-08-05&id=A')
    ]:
        url = f"{base}/api/export-excel?{rparams}"
        with urllib.request.urlopen(url) as resp:
            assert resp.status == 200
            content = resp.read()
            # Verify openpyxl can load the returned in-memory stream directly
            wb = openpyxl.load_workbook(io.BytesIO(content))
            sheet = wb.active
            rows = list(sheet.iter_rows(values_only=True))
            print(f"  [PASS] /api/export-excel ({rtype}) => Valid XLSX! Rows: {len(rows)}, Sheet Title: '{sheet.title}'")
            assert len(rows) == 25  # 1 header + 24 hourly rows

    print("\n--- Testing dynamic PORT environment variable handling ---")
    test_port = 8899
    env = os.environ.copy()
    env["PORT"] = str(test_port)
    p = subprocess.Popen(
        [r"C:\Users\satha\AppData\Local\Programs\Python\Python311\python.exe", "server.py"],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    time.sleep(2)
    try:
        with urllib.request.urlopen(f"http://localhost:{test_port}/health") as resp:
            data = json.loads(resp.read().decode())
            print(f"  [PASS] Dynamic PORT={test_port} => Health Status:", data["status"], "| Environment:", data.get("environment"))
            assert data["status"] == "UP"
            assert data.get("environment") == "production"
    finally:
        p.terminate()
        p.wait()

    print("\n[ALL CLOUD BACKEND TESTS PASSED]")

if __name__ == '__main__':
    test_cloud_endpoints()
