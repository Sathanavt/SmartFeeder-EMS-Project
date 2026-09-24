import asyncio
import json
import os
import subprocess
import time
import urllib.request
import websockets

async def main():
    chrome_cmd = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "--headless=new",
        "--remote-debugging-port=9222",
        "--disable-gpu",
        "--window-size=1440,900",
        "--no-sandbox",
        "about:blank"
    ]
    proc = subprocess.Popen(chrome_cmd)
    try:
        await asyncio.sleep(2)
        
        with urllib.request.urlopen("http://localhost:9222/json") as resp:
            targets = json.loads(resp.read().decode())
        
        page_target = next(t for t in targets if t["type"] == "page")
        ws_url = page_target["webSocketDebuggerUrl"]
        
        async with websockets.connect(ws_url) as ws:
            msg_id = 1
            
            async def send(method, params=None):
                nonlocal msg_id
                msg_id += 1
                req = {"id": msg_id, "method": method}
                if params:
                    req["params"] = params
                await ws.send(json.dumps(req))
                return msg_id

            async def eval_js(expr):
                req_id = await send("Runtime.evaluate", {
                    "expression": expr,
                    "returnByValue": True,
                    "awaitPromise": True
                })
                while True:
                    msg = await asyncio.wait_for(ws.recv(), timeout=5.0)
                    data = json.loads(msg)
                    if data.get("id") == req_id:
                        res = data.get("result", {}).get("result", {})
                        if "value" in res:
                            return res["value"]
                        elif "description" in res:
                            return res["description"]
                        return res

            await send("Page.enable")
            await send("Runtime.enable")
            await send("Log.enable")

            # Navigate to localhost:8000
            await send("Page.navigate", {"url": "http://localhost:8000/"})
            
            # Wait for data load and rendering
            await asyncio.sleep(3)
            
            # Check Home view state
            home_state = await eval_js("""
            ({
                currentView: App.currentView,
                hasData: !!App.data,
                recordsTotal: App.data ? App.data.records.length : 0,
                currentDate: App.currentDateIso,
                currentHour: App.currentHour,
                b1Demand: document.getElementById('home-b1-demand').textContent,
                b1Voltage: document.getElementById('home-b1-voltage').textContent,
                b2Demand: document.getElementById('home-b2-demand').textContent,
                sldTotal: document.getElementById('sld-total-demand').textContent,
                chartInstances: Object.keys(ChartManager.instances),
                feedersChartHasData: !!(ChartManager.instances['chart-home-feeders-bar'] && ChartManager.instances['chart-home-feeders-bar'].data.datasets[0].data.length),
                energyChartHasData: !!(ChartManager.instances['chart-home-energy-bar'] && ChartManager.instances['chart-home-energy-bar'].data.datasets[0].data.length)
            })
            """)
            print("\n=== HOME DASHBOARD LIVE STATE ===")
            print(json.dumps(home_state, indent=2))
            
            # Navigate to Bus 1 and check
            await eval_js("App.navigateTo('bus1')")
            await asyncio.sleep(1)
            bus1_state = await eval_js("""
            ({
                view: App.currentView,
                f1Demand: document.getElementById('b1-f1-demand').textContent,
                f2Demand: document.getElementById('b1-f2-demand').textContent,
                s1Gen: document.getElementById('b1-solar-gen').textContent,
                bess1Power: document.getElementById('b1-bess-power').textContent,
                chartInstances: Object.keys(ChartManager.instances)
            })
            """)
            print("\n=== BUS 1 VIEW LIVE STATE ===")
            print(json.dumps(bus1_state, indent=2))
            
            # Navigate to Weather and check
            await eval_js("App.navigateTo('weather')")
            await asyncio.sleep(1)
            weather_state = await eval_js("""
            ({
                view: App.currentView,
                curTemp: document.getElementById('weather-cur-temp').textContent,
                curHum: document.getElementById('weather-cur-hum').textContent,
                chartInstances: Object.keys(ChartManager.instances)
            })
            """)
            print("\n=== WEATHER VIEW LIVE STATE ===")
            print(json.dumps(weather_state, indent=2))

            # Navigate to Feeder Analysis and check
            await eval_js("App.navigateTo('feeder', {feederId: 1})")
            await asyncio.sleep(1)
            feeder_state = await eval_js("""
            ({
                view: App.currentView,
                feederId: App.activeFeederId,
                curDemand: document.getElementById('feeder-cur-demand').textContent,
                peakDemand: document.getElementById('feeder-peak-demand').textContent,
                chartInstances: Object.keys(ChartManager.instances)
            })
            """)
            print("\n=== FEEDER 1 VIEW LIVE STATE ===")
            print(json.dumps(feeder_state, indent=2))

            # Navigate back to Home and capture a screenshot
            await eval_js("App.navigateTo('home')")
            await asyncio.sleep(1)
            
            # Capture screenshot
            ss_id = await send("Page.captureScreenshot", {"format": "png"})
            while True:
                msg = await asyncio.wait_for(ws.recv(), timeout=5.0)
                data = json.loads(msg)
                if data.get("id") == ss_id:
                    import base64
                    img_data = base64.b64decode(data["result"]["data"])
                    with open("dashboard_screenshot.png", "wb") as f:
                        f.write(img_data)
                    print("\n[SUCCESS] Screenshot saved as dashboard_screenshot.png")
                    break

    finally:
        proc.terminate()

if __name__ == "__main__":
    asyncio.run(main())
