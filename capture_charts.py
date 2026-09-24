import asyncio
import json
import subprocess
import time
import urllib.request
import websockets
import base64

async def main():
    chrome_cmd = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "--headless=new",
        "--remote-debugging-port=9222",
        "--disable-gpu",
        "--window-size=1440,1200",
        "--no-sandbox",
        "http://localhost:8000/"
    ]
    proc = subprocess.Popen(chrome_cmd)
    try:
        await asyncio.sleep(3)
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
                if params: req["params"] = params
                await ws.send(json.dumps(req))
                return msg_id

            await send("Page.enable")
            await asyncio.sleep(2)
            
            # Scroll down to reveal bar charts
            req_eval = await send("Runtime.evaluate", {"expression": "window.scrollTo(0, 600)"})
            await asyncio.sleep(1)
            
            ss_id = await send("Page.captureScreenshot", {"format": "png"})
            while True:
                msg = await asyncio.wait_for(ws.recv(), timeout=5.0)
                data = json.loads(msg)
                if data.get("id") == ss_id:
                    img_data = base64.b64decode(data["result"]["data"])
                    with open("dashboard_charts_screenshot.png", "wb") as f:
                        f.write(img_data)
                    print("[SUCCESS] Screenshot saved as dashboard_charts_screenshot.png")
                    break
    finally:
        proc.terminate()

if __name__ == "__main__":
    asyncio.run(main())
