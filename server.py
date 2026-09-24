import http.server
import socketserver
import os
import json
import math
import io
import urllib.parse
from openpyxl import Workbook

HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", 8000))
DIRECTORY = os.path.dirname(os.path.abspath(__file__))

class SCADAHttpHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def end_headers(self):
        # Enable CORS and disable aggressive caching for live development
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        super().end_headers()

    def send_json(self, data, status=200):
        def sanitize(obj):
            if isinstance(obj, float):
                if math.isnan(obj) or math.isinf(obj):
                    return None
                return obj
            elif isinstance(obj, dict):
                return {k: sanitize(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [sanitize(v) for v in obj]
            return obj
        clean_data = sanitize(data)
        content = json.dumps(clean_data, allow_nan=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        # Health Check Endpoint
        if path == '/health':
            self.send_json({
                "status": "UP",
                "service": "SmartFeeder SCADA EMS",
                "system": "SMART ENERGY MANAGEMENT SYSTEM",
                "substation": "110/11 kV Distribution Substation",
                "records": 1056,
                "environment": "production" if os.environ.get("PORT") else "development"
            })
            return

        # Full SCADA REST Backend Endpoints
        if path.startswith('/api/'):
            if path == '/api/export-excel':
                self.handle_excel_export(parsed.query)
                return

            data_path = os.path.join(DIRECTORY, 'data', 'data.json')
            if not os.path.exists(data_path):
                self.send_json({"error": "Data file not found"}, status=404)
                return

            with open(data_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            if path == '/api/status':
                self.send_json({
                    "status": "ONLINE",
                    "substation": data['meta']['substation'],
                    "system": data['meta']['system_title'],
                    "total_records": data['meta']['total_records'],
                    "start_date": data['meta']['start_date'],
                    "end_date": data['meta']['end_date'],
                    "total_days": data['meta']['total_days']
                })
                return
            elif path == '/api/data':
                self.send_json(data)
                return
            elif path == '/api/dates':
                self.send_json(data.get('dates', []))
                return
            elif path == '/api/telemetry':
                d_iso = query.get('date', ['2026-08-05'])[0]
                h_val = int(query.get('hour', ['12'])[0])
                rec = next((r for r in data['records'] if r['date_iso'] == d_iso and r['hour'] == h_val), None)
                if rec:
                    self.send_json(rec)
                else:
                    self.send_json({"error": "Telemetry record not found", "date": d_iso, "hour": h_val}, status=404)
                return
            elif path == '/api/feeders':
                d_iso = query.get('date', ['2026-08-05'])[0]
                recs = [r for r in data['records'] if r['date_iso'] == d_iso]
                peaks = data.get('daily_peaks', {}).get(d_iso, {})
                self.send_json({"date": d_iso, "records": recs, "peaks": peaks})
                return
            elif path == '/api/weather':
                d_iso = query.get('date', ['2026-08-05'])[0]
                recs = [r for r in data['records'] if r['date_iso'] == d_iso]
                self.send_json({"date": d_iso, "records": recs})
                return
            elif path == '/api/solar':
                d_iso = query.get('date', ['2026-08-05'])[0]
                s_id = query.get('id', ['A'])[0]
                recs = [r for r in data['records'] if r['date_iso'] == d_iso]
                self.send_json({"date": d_iso, "solar_id": s_id, "records": recs})
                return
            elif path == '/api/bess':
                d_iso = query.get('date', ['2026-08-05'])[0]
                b_id = query.get('id', ['A'])[0]
                recs = [r for r in data['records'] if r['date_iso'] == d_iso]
                self.send_json({"date": d_iso, "bess_id": b_id, "records": recs})
                return
            else:
                self.send_json({"error": "Unknown API endpoint"}, status=404)
                return

        return super().do_GET()

    def handle_excel_export(self, query_string):
        params = urllib.parse.parse_qs(query_string)
        report_type = params.get('type', ['feeder'])[0]
        date_iso = params.get('date', ['2026-08-05'])[0]
        entity_id = params.get('id', ['1'])[0]
        
        data_path = os.path.join(DIRECTORY, 'data', 'data.json')
        if not os.path.exists(data_path):
            self.send_error(404, "Data file not found")
            return
            
        with open(data_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        records = [r for r in data['records'] if r['date_iso'] == date_iso]
        if not records:
            self.send_error(404, f"No records found for date {date_iso}")
            return
            
        wb = Workbook()
        ws = wb.active
        date_str = records[0]['date_str']
        
        if report_type == 'feeder':
            f_num = int(entity_id)
            f_key = f"f{f_num}"
            ws.title = f"Feeder_{f_num}_Report"
            headers = [
                'Time', 'Actual Demand', 'Forecast Demand', 'Forecast Error %',
                'Voltage', 'Voltage Data Type', 'Frequency', 'Frequency Data Type',
                'Power Factor', 'Power Factor Data Type'
            ]
            ws.append(headers)
            for r in records:
                err = r[f"{f_key}_demand_error"]
                ws.append([
                    r['time_interval'],
                    r[f"{f_key}_demand"],
                    r[f"{f_key}_demand_forecast"],
                    f"{err}%" if err is not None else "N/A",
                    r[f"{f_key}_voltage"],
                    "Synthetic Simulation Data",
                    r['system_frequency'],
                    "Synthetic Simulation Data",
                    r[f"{f_key}_pf"],
                    "Synthetic Simulation Data"
                ])
        elif report_type == 'weather':
            ws.title = "Weather_Report"
            headers = [
                'Time', 'Actual Temperature', 'Forecast Temperature', 'Temperature Error %',
                'Actual Humidity', 'Forecast Humidity', 'Humidity Error %',
                'Actual Precipitation', 'Forecast Precipitation', 'Precipitation Error %'
            ]
            ws.append(headers)
            for r in records:
                t_err = r['temperature_error']
                h_err = r['humidity_error']
                p_err = r['precipitation_error']
                ws.append([
                    r['time_interval'],
                    r['temperature'],
                    r['temperature_forecast'],
                    f"{t_err}%" if t_err is not None else "N/A",
                    r['humidity'],
                    r['humidity_forecast'],
                    f"{h_err}%" if h_err is not None else "N/A",
                    r['precipitation'],
                    r['precipitation_forecast'],
                    f"{p_err}%" if p_err is not None else "N/A"
                ])
        elif report_type == 'solar':
            s_id = entity_id.upper()
            s_num = 1 if s_id == 'A' else 2
            s_key = f"solar{s_num}_gen"
            ws.title = f"Solar_{s_id}_Report"
            headers = [
                'Time', 'Actual Solar Generation', 'Forecast Solar Generation',
                'Forecast Error %', 'Solar Utilized', 'Temperature'
            ]
            ws.append(headers)
            for r in records:
                err = r[f"{s_key}_error"]
                ws.append([
                    r['time_interval'],
                    r[s_key],
                    r[f"{s_key}_forecast"],
                    f"{err}%" if err is not None else "N/A",
                    "N/A",
                    r['temperature']
                ])
        elif report_type == 'bess':
            b_id = entity_id.upper()
            b_num = 1 if b_id == 'A' else 2
            b_key = f"bess{b_num}"
            ws.title = f"BESS_{b_id}_Report"
            headers = [
                'Time', 'Actual Power', 'Forecast Power', 'Power Error %',
                'Actual Energy', 'Forecast Energy', 'Energy Error %',
                'Actual SOC', 'Forecast SOC', 'SOC Error %',
                'Actual SOH', 'Forecast SOH', 'SOH Error %',
                'Operating Status', 'Available BESS Capacity'
            ]
            ws.append(headers)
            for r in records:
                p_err = r[f"{b_key}_power_error"]
                e_err = r[f"{b_key}_energy_error"]
                soc_err = r[f"{b_key}_soc_error"]
                soh_err = r[f"{b_key}_soh_error"]
                ws.append([
                    r['time_interval'],
                    r[f"{b_key}_power"],
                    r[f"{b_key}_power_forecast"],
                    f"{p_err}%" if p_err is not None else "N/A",
                    r[f"{b_key}_energy"],
                    r[f"{b_key}_energy_forecast"],
                    f"{e_err}%" if e_err is not None else "N/A",
                    r[f"{b_key}_soc"],
                    r[f"{b_key}_soc_forecast"],
                    f"{soc_err}%" if soc_err is not None else "N/A",
                    r[f"{b_key}_soh"],
                    r[f"{b_key}_soh_forecast"],
                    f"{soh_err}%" if soh_err is not None else "N/A",
                    r[f"{b_key}_status"],
                    r[f"{b_key}_capacity"]
                ])

        filename = f"SmartFeeder_Hourly_Report_{date_str}.xlsx"
        bio = io.BytesIO()
        wb.save(bio)
        bio.seek(0)
        content = bio.getvalue()

        self.send_response(200)
        self.send_header('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
        self.send_header('Content-Length', str(len(content)))
        self.end_headers()
        self.wfile.write(content)

def start_server():
    handler = SCADAHttpHandler
    host = HOST
    env_port = os.environ.get("PORT")

    http.server.ThreadingHTTPServer.allow_reuse_address = True

    if env_port:
        port = int(env_port)
        with http.server.ThreadingHTTPServer((host, port), handler) as httpd:
            print("============================================================")
            print(" SMART ENERGY MANAGEMENT SYSTEM - SCADA EMS Server")
            print(f" Cloud Mode Active: Listening on http://{host}:{port}/")
            print(f" Health Check Endpoint: http://{host}:{port}/health")
            print("============================================================")
            httpd.serve_forever()
    else:
        base_port = PORT
        for p in range(base_port, base_port + 20):
            try:
                with http.server.ThreadingHTTPServer((host, p), handler) as httpd:
                    print("============================================================")
                    print(" SMART ENERGY MANAGEMENT SYSTEM - SCADA EMS Server")
                    print(f" Local Mode Active: Listening on http://localhost:{p}/ (all interfaces {host}:{p})")
                    print(f" Health Check Endpoint: http://localhost:{p}/health")
                    print("============================================================")
                    httpd.serve_forever()
                    break
            except OSError:
                print(f"Port {p} is in use, trying next...")

if __name__ == '__main__':
    start_server()
