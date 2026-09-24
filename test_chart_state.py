import asyncio
import json
import urllib.request
import websockets

async def test():
    with urllib.request.urlopen('http://localhost:9222/json') as resp:
        targets = json.loads(resp.read().decode())
    target = next(t for t in targets if t['type'] == 'page')
    async with websockets.connect(target['webSocketDebuggerUrl']) as ws:
        await ws.send(json.dumps({
            'id': 100,
            'method': 'Runtime.evaluate',
            'params': {
                'expression': 'JSON.stringify({ hasChartManager: typeof ChartManager !== "undefined", instances: typeof ChartManager !== "undefined" ? Object.keys(ChartManager.instances) : [] })',
                'returnByValue': True
            }
        }))
        while True:
            resp = json.loads(await ws.recv())
            if resp.get('id') == 100:
                print('ChartManager Result:', resp['result']['result']['value'])
                break

if __name__ == '__main__':
    asyncio.run(test())
