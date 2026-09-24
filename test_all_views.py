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

            # Navigate to localhost:8000
            await send("Page.navigate", {"url": "http://localhost:8000/"})
            await asyncio.sleep(3)
            
            # 1. HOME VIEW
            home = await eval_js("""
            ({
                b1Demand: document.getElementById('home-b1-demand').textContent,
                b2Demand: document.getElementById('home-b2-demand').textContent,
                temp: document.getElementById('home-weather-temp').textContent,
                humidity: document.getElementById('home-weather-humidity').textContent,
                sldTotal: document.getElementById('sld-total-demand').textContent,
                feedersChartInstances: !!ChartManager.instances['chart-home-feeders-bar'],
                energyChartInstances: !!ChartManager.instances['chart-home-energy-bar']
            })
            """)
            print("[PAGE: HOME]", json.dumps(home))

            # 2. BUS 1 VIEW
            await eval_js("App.navigateTo('bus1')")
            await asyncio.sleep(0.5)
            bus1 = await eval_js("""
            ({
                f1: document.getElementById('b1-f1-demand').textContent,
                f2: document.getElementById('b1-f2-demand').textContent,
                f3: document.getElementById('b1-f3-demand').textContent,
                f4: document.getElementById('b1-f4-demand').textContent,
                solarGen: document.getElementById('b1-solar-gen').textContent,
                bessPower: document.getElementById('b1-bess-power').textContent
            })
            """)
            print("[PAGE: BUS 1]", json.dumps(bus1))

            # 3. BUS 2 VIEW
            await eval_js("App.navigateTo('bus2')")
            await asyncio.sleep(0.5)
            bus2 = await eval_js("""
            ({
                f5: document.getElementById('b2-f5-demand').textContent,
                f6: document.getElementById('b2-f6-demand').textContent,
                f7: document.getElementById('b2-f7-demand').textContent,
                f8: document.getElementById('b2-f8-demand').textContent,
                solarGen: document.getElementById('b2-solar-gen').textContent,
                bessPower: document.getElementById('b2-bess-power').textContent
            })
            """)
            print("[PAGE: BUS 2]", json.dumps(bus2))

            # 4. WEATHER VIEW
            await eval_js("App.navigateTo('weather')")
            await asyncio.sleep(0.5)
            weather = await eval_js("""
            ({
                tempChart: !!ChartManager.instances['chart-weather-temp'],
                humChart: !!ChartManager.instances['chart-weather-hum'],
                precipChart: !!ChartManager.instances['chart-weather-precip'],
                tableRows: document.getElementById('weather-error-tbody').children.length
            })
            """)
            print("[PAGE: WEATHER]", json.dumps(weather))

            # 5. FEEDER 1 ANALYSIS
            await eval_js("App.navigateTo('feeder', {feederId: 1})")
            await asyncio.sleep(0.5)
            feeder = await eval_js("""
            ({
                title: document.getElementById('feeder-analysis-name').textContent,
                peakVal: document.getElementById('feeder-peak-val').textContent,
                peakTime: document.getElementById('feeder-peak-time').textContent,
                peakDuration: document.getElementById('feeder-peak-duration').textContent,
                demandChart: !!ChartManager.instances['chart-feeder-demand'],
                tableRows: document.getElementById('feeder-error-tbody').children.length
            })
            """)
            print("[PAGE: FEEDER 1]", json.dumps(feeder))

            # 6. SOLAR A ANALYSIS
            await eval_js("App.navigateTo('solar', {solarId: 'A'})")
            await asyncio.sleep(0.5)
            solar = await eval_js("""
            ({
                title: document.getElementById('solar-analysis-title').textContent,
                capacity: document.getElementById('solar-analysis-capacity').textContent,
                genChart: !!ChartManager.instances['chart-solar-gen'],
                tableRows: document.getElementById('solar-error-tbody').children.length
            })
            """)
            print("[PAGE: SOLAR A]", json.dumps(solar))

            # 7. BESS A ANALYSIS
            await eval_js("App.navigateTo('bess', {bessId: 'A'})")
            await asyncio.sleep(0.5)
            bess = await eval_js("""
            ({
                title: document.getElementById('bess-analysis-title').textContent,
                powerChart: !!ChartManager.instances['chart-bess-power'],
                energyChart: !!ChartManager.instances['chart-bess-energy'],
                socChart: !!ChartManager.instances['chart-bess-soc'],
                sohChart: !!ChartManager.instances['chart-bess-soh'],
                tableRows: document.getElementById('bess-error-tbody').children.length
            })
            """)
            print("[PAGE: BESS A]", json.dumps(bess))

    finally:
        proc.terminate()

if __name__ == "__main__":
    asyncio.run(main())
