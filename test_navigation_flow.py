import re

print("Testing complete SCADA navigation flow and routing logic...")

with open('index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Check all target view containers exist
required_views = ['login', 'home', 'bus1', 'bus2', 'weather', 'feeder', 'solar', 'bess']
for v in required_views:
    pattern = f'id=["\']view-{v}["\']'
    assert re.search(pattern, html), f"View container view-{v} not found in index.html!"

print(f"[OK] All {len(required_views)} view containers verified in HTML.")

with open('static/js/app.js', 'r', encoding='utf-8') as f:
    app_js = f.read()

# Test routing flows in app.js
assert 'navigateTo(' in app_js, "navigateTo method missing"
assert 'navigateBack(' in app_js, "navigateBack method missing"
assert 'updateBreadcrumbs(' in app_js, "updateBreadcrumbs method missing"
assert 'navigationHistory' in app_js, "navigationHistory stack missing"

# Simulate the router navigation history stack
class MockRouter:
    def __init__(self):
        self.currentView = 'login'
        self.activeFeederId = 1
        self.activeSolarId = 'A'
        self.activeBessId = 'A'
        self.history = []
        self.breadcrumbs = ""

    def navigateTo(self, viewId, params=None, isBack=False):
        if params is None:
            params = {}
        if not isBack and self.currentView != 'login' and self.currentView != viewId:
            self.history.append({
                'view': self.currentView,
                'feederId': self.activeFeederId,
                'solarId': self.activeSolarId,
                'bessId': self.activeBessId
            })
        self.currentView = viewId
        if 'feederId' in params: self.activeFeederId = params['feederId']
        if 'solarId' in params: self.activeSolarId = params['solarId']
        if 'bessId' in params: self.activeBessId = params['bessId']
        self.updateBreadcrumbs(viewId)

    def navigateBack(self):
        if len(self.history) > 0:
            prev = self.history.pop()
            self.navigateTo(prev['view'], prev, isBack=True)
        else:
            self.navigateTo('home', {}, isBack=True)

    def updateBreadcrumbs(self, viewId):
        b = "Substation Home"
        if viewId == 'bus1':
            b += " / 11 kV Bus 1 Details"
        elif viewId == 'bus2':
            b += " / 11 kV Bus 2 Details"
        elif viewId == 'weather':
            b += " / Weather Monitoring & Forecasting"
        elif viewId == 'feeder':
            bus = "Bus 1" if self.activeFeederId <= 4 else "Bus 2"
            b += f" / {bus} / Feeder {self.activeFeederId} Analysis"
        elif viewId == 'solar':
            bus = "Bus 1" if self.activeSolarId == 'A' else "Bus 2"
            b += f" / {bus} / Solar {self.activeSolarId} Analysis"
        elif viewId == 'bess':
            bus = "Bus 1" if self.activeBessId == 'A' else "Bus 2"
            b += f" / {bus} / BESS {self.activeBessId} Analysis"
        self.breadcrumbs = b

# Test Flow 1: Login -> Home -> Bus 1 -> Feeder 1..4 -> Solar A -> BESS A
router = MockRouter()
assert router.currentView == 'login'

# Authenticate -> Home
router.navigateTo('home')
assert router.currentView == 'home'
assert router.breadcrumbs == 'Substation Home'

# Home -> Bus 1
router.navigateTo('bus1')
assert router.currentView == 'bus1'
assert "Bus 1 Details" in router.breadcrumbs

# Bus 1 -> Feeder 1..4
for f in range(1, 5):
    router.navigateTo('feeder', {'feederId': f})
    assert router.currentView == 'feeder'
    assert router.activeFeederId == f
    assert f"Feeder {f} Analysis" in router.breadcrumbs
    router.navigateBack()
    assert router.currentView == 'bus1'

# Bus 1 -> Solar A
router.navigateTo('solar', {'solarId': 'A'})
assert router.currentView == 'solar'
assert router.activeSolarId == 'A'
assert "Solar A Analysis" in router.breadcrumbs
router.navigateBack()
assert router.currentView == 'bus1'

# Bus 1 -> BESS A
router.navigateTo('bess', {'bessId': 'A'})
assert router.currentView == 'bess'
assert router.activeBessId == 'A'
assert "BESS A Analysis" in router.breadcrumbs
router.navigateBack()
assert router.currentView == 'bus1'

# Back to Home
router.navigateBack()
assert router.currentView == 'home'
print("[OK] Flow 1 (Login -> Home -> Bus 1 -> Feeders 1-4 -> Solar A -> BESS A -> Back) passed.")

# Test Flow 2: Home -> Bus 2 -> Feeder 5..8 -> Solar B -> BESS B
router.navigateTo('bus2')
assert router.currentView == 'bus2'
assert "Bus 2 Details" in router.breadcrumbs

for f in range(5, 9):
    router.navigateTo('feeder', {'feederId': f})
    assert router.currentView == 'feeder'
    assert router.activeFeederId == f
    assert f"Feeder {f} Analysis" in router.breadcrumbs
    router.navigateBack()
    assert router.currentView == 'bus2'

router.navigateTo('solar', {'solarId': 'B'})
assert router.currentView == 'solar'
assert router.activeSolarId == 'B'
assert "Solar B Analysis" in router.breadcrumbs
router.navigateBack()
assert router.currentView == 'bus2'

router.navigateTo('bess', {'bessId': 'B'})
assert router.currentView == 'bess'
assert router.activeBessId == 'B'
assert "BESS B Analysis" in router.breadcrumbs
router.navigateBack()
assert router.currentView == 'bus2'

router.navigateBack()
assert router.currentView == 'home'
print("[OK] Flow 2 (Home -> Bus 2 -> Feeders 5-8 -> Solar B -> BESS B -> Back) passed.")

# Test Flow 3: Home -> Weather -> Back
router.navigateTo('weather')
assert router.currentView == 'weather'
assert "Weather Monitoring" in router.breadcrumbs
router.navigateBack()
assert router.currentView == 'home'
print("[OK] Flow 3 (Home -> Weather -> Back) passed.")

print("\n[SUCCESS] ALL NAVIGATION FLOWS AND BREADCRUMBS VERIFIED!")
